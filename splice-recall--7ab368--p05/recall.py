#!/usr/bin/env python3
"""Audit existing samples on two translation-based core splices. Python 3.10+."""
import argparse
import csv
import hashlib
import io
import json
import os
import re
import shutil
import sys
import tempfile
from bisect import bisect_right
from collections import Counter, defaultdict
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

M, CM = 1_000_000, 10_000  # integer micrometres
ANCHOR = ["hole", "core", "section"]
SAMPLE = ["sample_id", *ANCHOR, "top_cm", "bottom_cm"]
VERS = ["top_m", "bottom_m", "fraction", "selected_cm"]
SUMMARY = [*(f"{v}_{k}" for v in ("old", "new") for k in VERS),
           "shift_m", "decision", "review_flags"]
PIECE = ["sample_id", *ANCHOR, "from_cm", "to_cm", "old_from_m", "old_to_m",
         "new_from_m", "new_to_m", "old_status", "new_status", "old_segments", "new_segments"]
NUMBER = re.compile(r"[+-]?(?:[0-9]{1,8}(?:\.[0-9]{0,6})?|\.[0-9]{1,6})\Z")


class InputError(ValueError):
    pass


def units(value, unit):
    if not NUMBER.fullmatch(value.strip()):
        raise InputError(f"invalid decimal {value!r} (plain decimal, up to 6 places)")
    value_um = Decimal(value) * unit
    if value_um != int(value_um):
        raise InputError("depth finer than 1 micrometre")
    return int(value_um)


def number(i, unit):
    d = Decimal(i) / unit
    return format(d, "f")


def share(kept, width):
    return format(Decimal(kept) / width, ".6f")


def table(path, required):
    try:
        with path.open(encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file, strict=True)
            fields = reader.fieldnames or []
            if len(set(fields)) != len(fields) or "" in fields or not set(required) <= set(fields):
                raise InputError(f"{path}: duplicate, empty or missing column; required {required}")
            rows = []
            for row in reader:
                if None in row or None in row.values():
                    raise InputError(f"{path}:{reader.line_num}: wrong number of fields")
                rows.append((reader.line_num, row))
            return fields, rows
    except csv.Error as err:
        raise InputError(f"{path}: {err}") from err


def unique(mapping, key, value):
    if key in mapping:
        raise InputError(f"duplicate identity {key!r}")
    mapping[key] = value


def identity(row, fields):
    key = tuple(row[k] for k in fields)
    if any(not part.strip() or part != part.strip() for part in key):
        raise InputError(f"empty or whitespace-padded identity {key!r}")
    return key


def read_index(path, required, make_key_value):
    _, rows = table(path, required)
    result = {}
    for line, row in rows:
        try:
            key, value = make_key_value(row)
            unique(result, key, value)
        except InputError as err:
            raise InputError(f"{path}:{line}: {err}") from err
    return result


@dataclass(frozen=True)
class Segment:
    name: str
    core: tuple
    a: int
    b: int


class Version:
    def __init__(self, folder):
        self.offsets = read_index(folder / "offsets.csv", ["hole", "core", "offset_m"],
                                  lambda r: (identity(r, ANCHOR[:2]), units(r["offset_m"], M)))

        def segment(r):
            core = identity(r, ANCHOR[:2])
            name, = identity(r, ["segment_id"])
            if core not in self.offsets:
                raise InputError(f"splice core {core!r} has no offset")
            a, b = [units(r[k], M) + self.offsets[core] for k in ("from_csf_m", "to_csf_m")]
            if a >= b:
                raise InputError("splice bottom must exceed top")
            return name, Segment(name, core, a, b)

        segments = read_index(folder / "splice.csv",
                              ["segment_id", *ANCHOR[:2], "from_csf_m", "to_csf_m"], segment)
        if not segments:
            raise InputError(f"{folder}: empty splice coverage; provide the selected segment table")
        # Keep all active segment IDs, including conflicting selections.
        starts, stops = defaultdict(list), defaultdict(list)
        for s in segments.values():
            starts[s.a].append(s)
            stops[s.b].append(s)
        self.cuts = sorted(set(starts) | set(stops))
        self.active = []
        live = set()
        for x in self.cuts:
            live.difference_update(stops[x])
            live.update(starts[x])
            self.active.append(tuple(sorted(live, key=lambda s: s.name)))
        self.terminal = tuple(sorted(stops[self.cuts[-1]], key=lambda s: s.name))

    def locate(self, depth, core, point):
        if depth < self.cuts[0] or depth > self.cuts[-1] or (depth == self.cuts[-1] and not point):
            return "outside", (), False
        live = self.active[bisect_right(self.cuts, depth) - 1]
        if point and depth == self.cuts[-1]:
            live = self.terminal
        if not live:
            return "gap", (), False
        selected = any(s.core == core for s in live)
        if len(live) > 1:
            status = "overlap_selected" if selected else "overlap_other"
        else:
            status = "selected" if selected else "other_core"
        return status, tuple(s.name for s in live), selected


def section_row(r):
    key = identity(r, ANCHOR)
    top = units(r["top_csf_m"], M)
    length = units(r["length_cm"], CM) if r["length_cm"].strip() else None
    if length is not None and length <= 0:
        raise InputError("section length must be positive")
    return key, (top, length)


def evaluate(row, sections, versions):
    out = {**row, **dict.fromkeys(SUMMARY, "")}
    core = tuple(row[k] for k in ANCHOR[:2])
    key = (*core, row["section"])
    flags = set()
    def unresolved(reason):
        out.update(decision="unresolved", review_flags=reason)
        return out, []

    if key not in sections:
        return unresolved("missing_section")
    if not row["top_cm"].strip() or not row["bottom_cm"].strip():
        return unresolved("missing_sample_bounds")
    top, bottom = (units(row[k], CM) for k in ("top_cm", "bottom_cm"))
    datum, length = sections[key]
    if top < 0 or bottom < top or (length is not None and bottom > length):
        raise InputError("invalid interval or sample beyond section length")
    is_point = top == bottom
    origins = []
    cuts = {top, bottom}
    for j, v in enumerate(versions):
        if core not in v.offsets:
            origins.append(None)
            flags.add(("old", "new")[j] + "_missing_offset")
            continue
        origin = datum + v.offsets[core]
        origins.append(origin)
        start = bisect_right(v.cuts, origin + top)
        stop = bisect_right(v.cuts, origin + bottom)
        cuts.update(c - origin for c in v.cuts[start:stop] if c < origin + bottom)
    bounds = sorted(cuts)
    ranges = [(top, top)] if is_point else zip(bounds, bounds[1:])
    kept = [0, 0]
    gained = lost = False
    pieces = []
    for a, b in ranges:
        piece = {k: row[k] for k in ["sample_id", *ANCHOR]}
        piece.update(from_cm=number(a, CM), to_cm=number(b, CM))
        selections = []
        for j, (name, v, origin) in enumerate(zip(("old", "new"), versions, origins)):
            if origin is None:
                status, ids, sel = "unmapped", (), False
                lo = hi = ""
            else:
                status, ids, sel = v.locate(origin+a, core, is_point)
                lo, hi = number(origin+a, M), number(origin+b, M)
            selections.append(sel)
            if sel:
                kept[j] += 1 if is_point else b-a
            if status in ("gap", "outside") or status.startswith("overlap"):
                flags.add(name+"_"+status)
            piece.update({name+"_from_m": lo, name+"_to_m": hi, name+"_status": status,
                          name+"_segments": json.dumps(ids, ensure_ascii=False)})
        gained |= selections == [False, True]
        lost |= selections == [True, False]
        pieces.append(piece)
    width = 1 if is_point else bottom - top
    for j, (name, origin) in enumerate(zip(("old", "new"), origins)):
        if origin is None:
            continue
        values = [number(origin+top, M), number(origin+bottom, M), share(kept[j], width),
                  "0" if is_point else number(kept[j], CM)]
        out.update({f"{name}_{k}": value for k, value in zip(VERS, values)})
        if 0 < kept[j] < width:
            flags.add(name+"_partial")
    if None in origins:
        decision = "unresolved"
    else:
        delta = origins[1] - origins[0]
        out["shift_m"] = number(delta, M)
        if gained and lost:
            decision = "redistributed"
        elif gained:
            decision = "gained"
        elif lost:
            decision = "lost"
        elif delta:
            decision = "moved"
        else:
            decision = "same"
    out.update(decision=decision, review_flags="|".join(sorted(flags)))
    return out, pieces


def write_csv(path, fields, rows):
    with path.open("x", newline="", encoding="utf-8") as file:
        w = csv.DictWriter(file, fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def run(bundle, output, reverse=False):
    if output.exists():
        raise InputError(f"output already exists: {output}; choose a new directory")
    meta = json.loads((bundle / "case.json").read_text(encoding="utf-8-sig"))
    if not isinstance(meta, dict) or meta.get("model") != "core_translation":
        raise InputError("case.json requires model=core_translation; nonlinear scales need a tie model")
    for key in ("expedition", "site", "old", "new"):
        if not isinstance(meta.get(key), str) or not meta[key].strip():
            raise InputError(f"case.json requires text {key}")
    order = ["new", "old"] if reverse else ["old", "new"]
    versions = [Version(bundle / name) for name in order]
    sections = read_index(bundle / "sections.csv", [*ANCHOR, "top_csf_m", "length_cm"], section_row)
    fields, samples = table(bundle / "samples.csv", SAMPLE)
    if set(fields) & set(SUMMARY):
        raise InputError("sample metadata conflicts with output columns")
    summaries, fragments, seen = [], [], {}
    for line, row in samples:
        try:
            sample_id, = identity(row, ["sample_id"])
            unique(seen, sample_id, line)
            summary, parts = evaluate(row, sections, versions)
        except InputError as err:
            raise InputError(f"samples.csv:{line}: {err}") from err
        summaries.append(summary)
        fragments.extend(parts)
    used = [Path("case.json"), Path("samples.csv"), Path("sections.csv")]
    used += [Path(v)/f for v in order for f in ("offsets.csv","splice.csv")]
    manifest = dict(expedition=meta["expedition"], site=meta["site"], model=meta["model"],
                    old=meta[order[0]], new=meta[order[1]], samples=len(samples), pieces=len(fragments),
                    decisions=dict(sorted(Counter(r["decision"] for r in summaries).items())),
                    inputs_sha256={str(f): hashlib.sha256((bundle/f).read_bytes()).hexdigest() for f in used})
    output.parent.mkdir(parents=True, exist_ok=True)
    temp = Path(tempfile.mkdtemp(prefix=".splice-recall-", dir=output.parent))
    try:
        write_csv(temp / "ledger.csv", [*fields, *SUMMARY], summaries)
        write_csv(temp / "pieces.csv", PIECE, fragments)
        (temp / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
        if output.exists():
            raise InputError(f"output already exists: {output}")
        os.rename(temp, output)
    finally:
        if temp.exists():
            shutil.rmtree(temp)
    return manifest


def reopen(bundle, output, reverse=False, sample=None):
    """Rebuild in isolation, then compare the three original report files."""
    if not output.is_dir():
        raise InputError(f"no report directory: {output}")
    with tempfile.TemporaryDirectory(prefix="check-splice-") as scratch:
        rebuilt = Path(scratch) / "replay"
        manifest = run(bundle, rebuilt, reverse)
        for name in ("manifest.json", "ledger.csv", "pieces.csv"):
            expected, archived = rebuilt / name, output / name
            if not archived.is_file():
                raise InputError(f"missing archived report file: {name}")
            if expected.read_bytes() != archived.read_bytes():
                raise InputError(f"replay differs in {name}; check case, direction and archived report")
        if sample is None:
            return manifest, None
        _, ledger = table(rebuilt / "ledger.csv", ["sample_id"])
        sample_rows = [r for _, r in ledger if r["sample_id"] == sample]
        if not sample_rows:
            raise InputError(f"unknown sample in checked report: {sample!r}")
        _, pieces = table(rebuilt / "pieces.csv", ["sample_id"])
        return manifest, {"summary": sample_rows[0],
                          "pieces": [row for _, row in pieces if row["sample_id"] == sample]}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("bundle", type=Path, help="case folder with two splice versions")
    cli.add_argument("output", type=Path, help="new report directory, or an archived one with --check")
    cli.add_argument("--reverse", action="store_true", help="use revised edition as the baseline")
    cli.add_argument("--check", action="store_true", help="reopen and replay an archived report")
    cli.add_argument("--sample", metavar="ID", help="show one sample and all of its pieces after checking")
    args = cli.parse_args()
    if args.sample is not None and not args.check:
        cli.error("--sample requires --check")
    try:
        if args.check:
            m, sample = reopen(args.bundle, args.output, args.reverse, args.sample)
            if sample is not None:
                print(json.dumps(sample, ensure_ascii=False, indent=2))
                return
            print("Verified archived manifest, ledger and pieces by replay.")
        else:
            m = run(args.bundle, args.output, args.reverse)
    except (OSError, ValueError, csv.Error) as err:
        cli.exit(2, f"splice-recall: {err}\n")
    print(f"{m['site']} | {m['old']} → {m['new']} | {m['samples']} samples, {m['pieces']} pieces")
    print(json.dumps(m["decisions"], ensure_ascii=False))


if __name__ == "__main__":
    main()
