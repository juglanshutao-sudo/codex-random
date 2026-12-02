"""Offline RadioText copy desk. Run python desk.py --help."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

from rds import EditorialSplit, capture

def quoted(value):
    return json.dumps(value, ensure_ascii=False)

def encode(value):
    return json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n"

def build_edition(cap, ids):
    if not ids:
        raise ValueError("select at least one message after inspection")
    messages, seen = [], set()
    for identity in ids:
        row = cap.get(identity).report()
        if row["id"] in seen:
            raise ValueError(f"duplicate selection {row['id']}")
        if row["status"] != "ready":
            raise ValueError(f"{row['id']} is {row['status']}; inspect its evidence with show")
        seen.add(row["id"])
        messages.append(row)
    doc = {"format":"rds-typesetter/edition-1", "capture_sha256":cap.digest, "messages":messages}
    if cap.splits:
        doc.update(format="rds-typesetter/edition-2", splits=cap.splits)
    return doc

def save_new(path, contents):
    # Publish only a completely written file; never overwrite an earlier edition.
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf8", dir=path.parent, delete=False) as file:
        name = file.name
        try:
            file.write(contents)
            file.flush()
            os.fsync(file.fileno())
            os.link(name,path)
        finally:
            os.unlink(name)

def parser():
    p = argparse.ArgumentParser(description="Reconstruct RadioText and trace the bytes an editor signs off.")
    commands = p.add_subparsers(dest="cmd", required=True)
    for name, desc in (("list","message inventory"),("replay","physical group ledger"),
                       ("show","character proof for one message"),("export","save selected ready copies"),
                       ("verify","reopen an edition against the original capture")):
        q = commands.add_parser(name, help=desc)
        q.add_argument("capture", type=Path, help="UTF-8 hex capture")
        if name != "verify":
            q.add_argument("--split", action="append", default=[], metavar="PI@LINE=REASON",
                           help="start an editorial epoch at this observed group (repeatable)")
        if name in ("list","replay","show"):
            q.add_argument("--at", type=int, metavar="LINE", help="stop after this physical input line")
        if name in ("list","replay"):
            q.add_argument("--pi", metavar="HEX", help="one four-digit programme identifier")
        if name == "show":
            q.add_argument("message", help="PI.epoch, e.g. A501.1")
            q.add_argument("--json", action="store_true", help="machine-readable cell evidence")
        if name == "export":
            q.add_argument("messages", nargs="+", help="IDs in desired publication order")
            q.add_argument("-o","--output", required=True, type=Path, help="new JSON edition")
        if name == "verify":
            q.add_argument("edition", type=Path)
    return p

def inventory(cap, pi):
    print("MESSAGE      TYPE FLAG  LINES        STATUS       END       COPY")
    for msg in cap.messages:
        if pi and msg.pi != pi:
            continue
        row = msg.report()
        visible = row["text"] if row["status"] == "ready" else row["preview"]
        print(f"{row['id']:<12} {msg.group:<4} {msg.flag:<5} {msg.opened:>4}–{msg.last_seen:<5} "
              f"{row['status']:<12} {row['boundary']:<9} {quoted(visible)}")

def ledger(cap, pi):
    print(" LINE  GROUPS A–D             TYPE  MESSAGE     SEG PAYLOAD")
    for ev in cap.events:
        if pi and pi != ev["pi"]:
            continue
        if "id" in ev:
            detail = f"{ev['id']:<11} {ev['address']:X}  {ev['payload']}"
            if "split_reason" in ev:
                detail += "  editorial split: " + quoted(ev["split_reason"])
            if "note" in ev:
                detail += "  " + ev["note"]
        else:
            detail = "other group"
        print(f"{ev['line']:>5}  {ev['words']}    {ev['group']:<4}  {detail}")

def show(row):
    print(f"{row['id']}  {row['group']} flag {row['flag']}  {row['status']}  boundary {row['boundary']}")
    print("Copy", quoted(row["text"] if row["status"] == "ready" else row["preview"]))
    print(f"Opened line {row['start_line']} ({row['start_reason']}), last group line {row['last_line']}")
    if row["closed_by_line"]:
        print(f"Closed by line {row['closed_by_line']} ({row['close_reason']})")
    for key, title in (("missing_addresses","Missing segments"),("conflict_offsets","Conflicting offsets"),
                       ("unsupported_offsets","Unsupported offsets")):
        if row[key]:
            print(title, ", ".join(str(n) for n in row[key]))
    print(" POS SEG  WIRE  GLYPH   HEX @ PHYSICAL LINE(S)")
    for cell in row["cells"]:
        witnesses = " / ".join(f"{v['hex']} @ {','.join(map(str,v['lines']))}" for v in cell["choices"])
        print(f"{cell['offset']:>4}   {cell['address']:X}  {cell['wire']:<5} "
              f"{quoted(cell['display']):<7} {witnesses or 'missing'}")

def verify(raw, path):
    def unique_fields(pairs):
        fields = {}
        for key, value in pairs:
            if key in fields:
                raise ValueError(f"duplicate edition field: {key}")
            fields[key] = value
        return fields

    doc = json.loads(path.read_text(encoding="utf8"), object_pairs_hook=unique_fields)
    if not isinstance(doc,dict) or doc.get("format") not in ("rds-typesetter/edition-1","rds-typesetter/edition-2"):
        raise ValueError("unknown edition format")
    splits = []
    if doc["format"] == "rds-typesetter/edition-2":
        records = doc.get("splits")
        if not isinstance(records, list) or not records:
            raise ValueError("edition requires a list of editorial splits")
        for record in records:
            if not isinstance(record, dict) or set(record) != {"pi","line","reason"}:
                raise ValueError("invalid editorial split")
            splits.append(EditorialSplit(**record))
    cap = capture(raw, splits=splits)
    if doc.get("capture_sha256") != cap.digest:
        raise ValueError("source capture SHA-256 differs")
    rows = doc.get("messages")
    if not isinstance(rows,list) or any(not isinstance(r,dict) or not isinstance(r.get("id"),str) for r in rows):
        raise ValueError("invalid edition message list")
    expected = build_edition(cap,[r["id"] for r in rows])
    # Serialized comparison also distinguishes JSON booleans from integers.
    if json.dumps(expected,sort_keys=True) != json.dumps(doc,sort_keys=True):
        raise ValueError("edition differs from reconstructed evidence")
    print(f"Verified {len(rows)} selected message(s) against {cap.digest}")

def main():
    a = parser().parse_args()
    try:
        raw = a.capture.read_bytes()
        if a.cmd == "verify":
            verify(raw, a.edition)
            return 0
        splits = [EditorialSplit.from_argument(spec) for spec in a.split]
        cap = capture(raw, getattr(a,"at",None), splits)
        pi = getattr(a,"pi",None)
        if pi is not None:
            if len(pi) != 4 or any(c not in "0123456789abcdefABCDEF" for c in pi):
                raise ValueError("--pi expects four hexadecimal digits")
            pi = pi.upper()
        if a.cmd == "list":
            inventory(cap,pi)
        elif a.cmd == "replay":
            ledger(cap,pi)
        elif a.cmd == "show":
            row = cap.get(a.message).report()
            if a.json:
                print(encode(row),end="")
            else:
                show(row)
        elif a.cmd == "export":
            edition = build_edition(cap,a.messages)
            save_new(a.output,encode(edition))
            print(f"Saved {len(edition['messages'])} selected message(s) to {a.output}")
    except (OSError,ValueError) as error:
        print(f"desk: {error}",file=sys.stderr)
        return 2
    return 0

if __name__ == "__main__":
    sys.exit(main())
