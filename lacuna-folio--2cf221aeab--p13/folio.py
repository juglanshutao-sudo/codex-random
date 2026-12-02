"""Lacuna Folio, a local edition workshop. All offsets are half-open byte offsets."""
import argparse
import csv
import hashlib
import io
import json
import os
import re
import tempfile
import sys
import unicodedata
from pathlib import Path
from xml.etree import ElementTree as ET

SCHEMA = "lacuna/1"
MAX_BYTES = 500_000
NAME = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9 _-]{0,38}[A-Za-z0-9_-])?\Z")


def need(condition, message):
    if not condition:
        raise ValueError(message)


def segments(raw):
    need(len(raw) <= MAX_BYTES, "source exceeds 500000 bytes")
    doc = raw.decode("utf-8")
    need(all(ch in "\n\r\t" or unicodedata.category(ch) not in {"Cc", "Cs"}
             and ord(ch) not in (0xFFFE, 0xFFFF) for ch in doc), "unsupported control character")
    out = []
    start = index = 0
    for part in re.findall(r"\s+|\S+", doc):
        stop = start + len(part.encode())
        if not part.isspace():
            index += 1
        out.append(dict(start=start, stop=stop, id=None if part.isspace() else index, text=part))
        start = stop
    need(index > 0, "source contains no words")
    return out


def new(raw):
    return dict(format=SCHEMA, sha256=hashlib.sha256(raw).hexdigest(), segments=segments(raw), editions={})


def raw_source(book):
    return "".join(s["text"] for s in book["segments"]).encode()


def words(book):
    return [s for s in book["segments"] if s["id"] is not None]


def indices(value, n):
    need(isinstance(value, list) and all(type(i) is int and 1 <= i <= n for i in value)
         and value == sorted(set(value)), "indices must be ordered unique source word IDs")


def checked(book):
    need(isinstance(book, dict) and set(book) == {"format", "sha256", "segments", "editions"}
         and book["format"] == SCHEMA, "invalid ledger schema")
    ss = book["segments"]
    need(isinstance(ss, list) and all(isinstance(s, dict) and isinstance(s.get("text"), str)
         and type(s.get("start")) is int and type(s.get("stop")) is int
         and (s.get("id") is None or type(s["id"]) is int) for s in ss), "bad segment")
    baseline = new(raw_source(book))
    need(baseline["sha256"] == book["sha256"] and baseline["segments"] == ss,
         "source hash, offsets, or word IDs disagree")
    n = len(words(book))
    need(isinstance(book["editions"], dict), "invalid edition table")
    for name, ed in book["editions"].items():
        need(NAME.fullmatch(name) and isinstance(ed, dict) and set(ed) == {"keep", "breaks"}, "invalid edition")
        for ids in ed.values():
            indices(ids, n)
        need(ed["keep"] and set(ed["breaks"]) <= set(ed["keep"][:-1]), "invalid breaks or empty edition")
    return book


def load(path):
    with Path(path).open(encoding="utf8") as f:
        return checked(json.load(f))


def select(expr, n):
    ids = []
    for part in expr.split(",") if expr else ():
        match = re.fullmatch(r"(\d+)(?:-(\d+))?", part)
        need(match, f"invalid range {part!r}")
        a = int(match[1])
        b = int(match[2] or a)
        need(1 <= a <= b <= n, "range outside source")
        need(not ids or ids[-1] < a, "ranges must increase and cannot overlap")
        ids.extend(range(a, b + 1))
    return ids


def edition(book, name, base, add, drop, breaks):
    need(NAME.fullmatch(name) and name not in book["editions"], "invalid or duplicate edition name")
    prior = book["editions"][base] if base else {"keep": [], "breaks": []}
    n = len(words(book))
    old = set(prior["keep"])
    adds = set(select(add, n))
    drops = set(select(drop, n))
    need(not (adds & old) and drops <= old, "add only omitted IDs and drop only retained IDs")
    keep = sorted((old - drops) | adds)
    ends = sorted(set(prior["breaks"]) & set(keep[:-1])) if breaks is None else select(breaks, n)
    book["editions"][name] = {"keep": keep, "breaks": ends}
    return checked(book)


def publish(path, data):
    # Atomic create-if-absent. Even competing writers cannot clobber an edition.
    path = Path(path)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = f.name
        try:
            f.write(data)
            f.flush()
            os.link(tmp, path)
        finally:
            os.unlink(tmp)


def dump(book):
    return (json.dumps(book, ensure_ascii=False, indent=2) + "\n").encode()


def poem(book, name):
    ed = book["editions"][name]
    ws = words(book)
    ends = set(ed["breaks"])
    return "".join(ws[i-1]["text"] + ("\n" if i in ends or i == ed["keep"][-1] else " ")
                   for i in ed["keep"])


def collate(book):
    names = list(book["editions"])
    buf = io.StringIO(newline="")
    out = csv.writer(buf)
    out.writerow(["id", "start_byte", "end_byte", "source"] + names)
    sets = [(set(e["keep"]), set(e["breaks"])) for e in book["editions"].values()]
    for s in words(book):
        i = s["id"]
        out.writerow([i, s["start"], s["stop"], s["text"]]
                     + ["break" if i in b else "keep" if i in k else "omit" for k, b in sets])
    return buf.getvalue()


def apparatus(book, left, right):
    """Describe the changes an editor must examine when collating two witnesses."""
    need(left != right, "choose two different witnesses")
    names = [left, right]
    readings = [book["editions"][name] for name in names]
    states = [(set(ed["keep"]), set(ed["breaks"])) for ed in readings]
    root = ET.Element("TEI", xmlns="http://www.tei-c.org/ns/1.0")
    desc = ET.SubElement(ET.SubElement(root, "teiHeader"), "fileDesc")
    title = ET.SubElement(desc, "titleStmt")
    ET.SubElement(title, "title").text = f"{left} and {right}: variation apparatus"
    ET.SubElement(ET.SubElement(desc, "publicationStmt"), "p").text = "Local workshop edition."
    source = ET.SubElement(desc, "sourceDesc")
    ET.SubElement(source, "p").text = "Source SHA-256 " + book["sha256"]
    witnesses = ET.SubElement(source, "listWit")
    for siglum, name in zip(("A", "B"), names):
        ET.SubElement(witnesses, "witness", {"xml:id": siglum}).text = name
    div = ET.SubElement(ET.SubElement(ET.SubElement(root, "text"), "body"), "div")
    ET.SubElement(div, "head").text = "Variants by source occurrence"
    entries = None
    run = []
    def emit():
        first, last = run[0], run[-1]
        app = ET.SubElement(entries, "app", n=f"{first['id']}-{last['id']}",
                            loc=f"utf8:{first['start']}-{last['stop']}")
        for tag, witness, (kept, breaks) in zip(("lem", "rdg"), ("#A", "#B"), states):
            rdg = ET.SubElement(app, tag, wit=witness)
            for s in run:
                if s["id"] in kept:
                    ET.SubElement(rdg, "w", n=str(s["id"])).text = s["text"]
                    if s["id"] in breaks:
                        ET.SubElement(rdg, "lb")
        run.clear()

    for s in words(book):
        i = s["id"]
        if (i in states[0][0], i in states[0][1]) != (i in states[1][0], i in states[1][1]):
            if entries is None:
                entries = ET.SubElement(div, "listApp")
            run.append(s)
        elif run:
            emit()
    if run:
        emit()
    if entries is None:
        ET.SubElement(div, "p").text = "These witnesses agree on every occurrence and line break."
    ET.indent(root)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def text(svg, x, y, value, size, **style):
    ET.SubElement(svg, "text", x=str(x), y=str(y), **{"font-size":str(size), **style}).text = value


def flow(book, name):
    ed = book["editions"][name]
    keep, ends = set(ed["keep"]), set(ed["breaks"])
    rows, line, x = [], [], 21
    for s in book["segments"]:
        if s["id"] is None:
            if line and re.search(r"[\n\r]", s["text"]):
                rows.append(line)
                line, x = [], 21
            continue
        width = sum(0 if unicodedata.combining(ch) else 2 if unicodedata.east_asian_width(ch) in "WF"
                    else 1 for ch in s["text"]) * 2.6
        need(0 < width <= 169, f"word {s['id']} too wide for plate")
        if x + width > 190:
            rows.append(line)
            line, x = [], 21
        line.append((x, width, s["text"] if s["id"] in keep else None))
        x += width + 2.6
        if s["id"] in ends:
            rows.append(line)
            line, x = [], 21
    if line:
        rows.append(line)
    return rows


def plates(book, name):
    rows = flow(book, name)
    per = 16
    for start in range(0, len(rows), per):
        svg = ET.Element("svg", xmlns="http://www.w3.org/2000/svg", width="210mm", height="297mm",
                         viewBox="0 0 210 297", **{"font-family":"DejaVu Sans, sans-serif","fill":"#28251f"})
        ET.SubElement(svg, "rect", x="0", y="0", width="210", height="297", fill="#faf6eb")
        text(svg, 20, 21, "L A C U N A    F O L I O", 3.3, fill="#8d3523")
        text(svg, 20, 45, name, min(12, 192 / max(1, len(name))), **{"font-family":"DejaVu Serif, serif"})
        ET.SubElement(svg, "path", d="M20 55 H190 M20 275 H190", fill="none", stroke="#827769", **{"stroke-width":".35"})
        for j, row in enumerate(rows[start:start+per]):
            y = 72 + j * 12
            for x, width, label in row:
                if label is None:
                    ET.SubElement(svg, "rect", x=f"{x:.2f}", y=str(y-3.5), width=f"{width:.2f}", height="3.8")
                else:
                    text(svg, f"{x:.2f}", y, label, 4, **{"font-family":"DejaVu Sans Mono, monospace"})
        text(svg, 20, 283, book["sha256"][:12].upper(), 3)
        text(svg, 190, 283, f"{start//per+1} / {(len(rows)+per-1)//per}", 3, **{"text-anchor":"end"})
        page_count = (len(rows) + per - 1) // per
        digits = max(3, len(str(page_count)))
        filename = f"plate-{start//per + 1:0{digits}d}.svg"
        yield filename, ET.tostring(svg, encoding="utf-8", xml_declaration=True)


def run(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    for cmd, args in {"init":"source output", "inspect":"ledger", "edit":"ledger name output",
                      "restore":"ledger output", "poem":"ledger name", "collate":"ledger",
                      "apparatus":"ledger left right output", "print":"ledger name output_directory"}.items():
        p = sub.add_parser(cmd)
        for arg in args.split():
            p.add_argument(arg)
        if cmd == "edit":
            p.add_argument("--from-edition")
            p.add_argument("--add", default="")
            p.add_argument("--drop", default="")
            p.add_argument("--break-after")
    a = parser.parse_args(argv)
    if a.cmd == "init":
        with Path(a.source).open("rb") as f:
            publish(a.output, dump(new(f.read(MAX_BYTES + 1))))
        return
    book = load(a.ledger)
    if a.cmd == "edit":
        publish(a.output, dump(edition(book, a.name, a.from_edition, a.add, a.drop, a.break_after)))
    elif a.cmd == "inspect":
        for s in words(book):
            print(f"{s['id']:5}   {s['start']:6}..{s['stop']:<6}  {s['text']}")
    elif a.cmd == "apparatus":
        publish(a.output, apparatus(book, a.left, a.right))
    elif a.cmd == "restore":
        publish(a.output, raw_source(book))
    elif a.cmd == "poem":
        print(poem(book, a.name), end="")
    elif a.cmd == "collate":
        print(collate(book), end="")
    else:
        dest = Path(a.output_directory)
        with tempfile.TemporaryDirectory(dir=dest.parent) as stage:
            temp = Path(stage) / "pages"
            temp.mkdir()
            for filename, plate in plates(book, a.name):
                (temp / filename).write_bytes(plate)
            # Reserve exclusively before publishing pages. Roll back partial output on error.
            dest.mkdir()
            moved = []
            try:
                for item in temp.iterdir():
                    target = dest / item.name
                    os.link(item, target)
                    moved.append(target)
            except OSError:
                for item in moved:
                    item.unlink()
                dest.rmdir()
                raise


if __name__ == "__main__":
    try:
        run()
    except (ValueError, OSError, KeyError, RecursionError) as exc:
        sys.exit(f"folio: {exc}")
