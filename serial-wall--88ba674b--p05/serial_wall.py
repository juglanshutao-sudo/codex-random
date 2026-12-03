"""Reconcile serial coverage statements from two UTF-8 KBART inventories."""
import argparse
import calendar
from collections import Counter, defaultdict
import csv
from dataclasses import dataclass
from datetime import date
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile

from wall import wall_bounds

REQUIRED = {"publication_title", "date_first_issue_online", "date_last_issue_online",
            "embargo_info", "coverage_depth"}
ISSN_FIELDS = ("print_identifier", "online_identifier")
DEPTHS = {"fulltext", "abstracts", "selected articles"}
MAX = date.max.toordinal()


def issn(value):
    compact = value.strip().upper().replace("-", "")
    if not re.fullmatch("[0-9]{7}[0-9X]", compact):
        return None
    checksum = sum((8-i)*int(n) for i, n in enumerate(compact[:7]))
    if (checksum + (10 if compact[-1] == "X" else int(compact[-1]))) % 11:
        return None
    return compact[:4] + "-" + compact[4:]


def full_date(text):
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", text):
        raise ValueError(f"expected YYYY-MM-DD: {text!r}")
    return date.fromisoformat(text)


def limits(text):
    if re.fullmatch("[0-9]{4}", text):
        return date(int(text), 1, 1).toordinal(), date(int(text), 12, 31).toordinal()
    if re.fullmatch("[0-9]{4}-[0-9]{2}", text):
        y, m = map(int, text.split("-"))
        return date(y, m, 1).toordinal(), date(y, m, calendar.monthrange(y, m)[1]).toordinal()
    point = full_date(text).toordinal()
    return point, point


@dataclass
class Row:
    side: str
    line: int
    raw: dict

    def get(self, name):
        return self.raw.get(name, "").strip()

    @property
    def title(self):
        return self.get("publication_title")

    @property
    def identifiers(self):
        return {code for field in ISSN_FIELDS if (code := issn(self.get(field)))}

    @property
    def ref(self):
        return f"{self.side}:{self.line}"


def read_file(path, side):
    data = path.read_bytes()
    try:
        # KBART has a physical record per line. Quotes in titles are literal.
        lines = data.decode("utf-8-sig").split("\n")
    except UnicodeDecodeError as exc:
        raise ValueError(f"{path}: invalid UTF-8 at byte {exc.start}") from exc
    header = [c.strip().lower() for c in lines[0].rstrip("\r").split("\t")]
    if "" in header or len(set(header)) != len(header) or REQUIRED - set(header):
        raise ValueError(f"{path}: invalid or duplicate header; required: {', '.join(sorted(REQUIRED))}")
    if not (set(ISSN_FIELDS) | {"title_id"}) & set(header):
        raise ValueError(f"{path}: expected title_id, print_identifier or online_identifier")
    rows = []
    for n, line in enumerate(lines[1:], 2):
        line = line.removesuffix("\r")
        if not line:
            continue
        fields = line.split("\t")
        if len(fields) != len(header):
            raise ValueError(f"{path}:{n}: expected {len(header)} fields; received {len(fields)}")
        rows.append(Row(side, n, dict(zip(header, fields))))
    return rows, {"filename": path.name, "sha256": hashlib.sha256(data).hexdigest(), "rows": len(rows)}


def identities(rows, policy):
    """Connected components retain all rivals until one-to-one identity is proven."""
    units = defaultdict(list)
    for row in rows:
        local = row.get("title_id")
        # Without a provider ID, require matching title and identifier tuple within a file.
        key = ("id", local) if local else ("issn", row.title.casefold(), tuple(sorted(row.identifiers)))
        if not local and not row.identifiers:
            key = ("line", row.line)
        units[row.side, key].append(row)
    groups = list(units.values())
    parents = list(range(len(groups)))

    def root(i):
        while parents[i] != i:
            parents[i] = parents[parents[i]]
            i = parents[i]
        return i

    tokens = {}
    issues = defaultdict(set)
    names = defaultdict(set)
    for i, group in enumerate(groups):
        ids = set().union(*(r.identifiers for r in group))
        keys = {("issn", k) for k in ids}
        if policy == "same-package" and group[0].get("title_id"):
            keys.add(("id", group[0].get("title_id")))
        if not keys:
            issues[i].add("no usable identifier for the selected identity policy")
        if len({r.title.casefold() for r in group if r.title}) > 1:
            issues[i].add("one local ID has multiple publication titles")
        for field in ISSN_FIELDS:
            if len({s for r in group if (s := issn(r.get(field)))}) > 1:
                issues[i].add(f"one local ID has conflicting {field}")
        for key in keys:
            if key in tokens:
                parents[root(i)] = root(tokens[key])
            else:
                tokens[key] = i
        for row in group:
            if row.title:
                names[row.title.strip().casefold()].add(i)

    # A matching spelling can flag an unresolved candidate, never prove identity.
    for indices in names.values():
        if len({groups[i][0].side for i in indices}) > 1 and len({root(i) for i in indices}) > 1:
            first = min(indices)
            for i in indices:
                issues[i].add("same title text has unresolved candidate identities")
                parents[root(i)] = root(first)
    components = defaultdict(list)
    for i in range(len(groups)):
        components[root(i)].append(i)
    for members in components.values():
        result = [r for i in members for r in groups[i]]
        flags = set().union(*(issues[i] for i in members))
        if len(members) > len({groups[i][0].side for i in members}):
            flags.add("identifier maps to multiple local titles in one file")
        by_side = {s: set().union(*(r.identifiers for r in result if r.side == s)) for s in ("old", "new")}
        if all(by_side.values()) and by_side["old"].isdisjoint(by_side["new"]):
            flags.add("candidate titles carry disjoint ISSNs")
        for field in ISSN_FIELDS:
            old = {issn(r.get(field)) for r in result if r.side == "old"} - {None}
            new = {issn(r.get(field)) for r in result if r.side == "new"} - {None}
            if old and new and old != new:
                flags.add(f"changed {field}: {','.join(sorted(old))} -> {','.join(sorted(new))}")
        ids = sorted({r.get("title_id") for r in result if r.get("title_id")})
        nums = sorted(set.union(*by_side.values()))
        if policy == "same-package" and len(ids) == 1:
            key = "id:" + ids[0]
        elif nums:
            key = "issn:" + "|".join(nums)
        else:
            key = "rows:" + "|".join(sorted(r.ref for r in result))
        yield key, result, sorted(flags)


def coverage(row, today, window):
    """Return possible envelope and guaranteed interior, inclusive, plus review reasons."""
    reasons = []
    certain = True

    def boundary(which):
        nonlocal certain
        field = f"date_{which}_issue_online"
        value = row.get(field)
        if value:
            try:
                span = limits(value)
            except ValueError:
                reasons.append(f"invalid {field}: {value}")
                certain = False
                return 1, MAX
            if span[0] != span[1]:
                reasons.append(f"partial precision {field}: {value}")
            return span
        issue_only = any(row.get(f"num_{which}_{f}_online") for f in ("vol", "issue"))
        if which == "last" and not issue_only:
            return today.toordinal(), today.toordinal()
        reasons.append(f"{'volume/issue only' if issue_only else 'unknown boundary'}: {field}")
        certain = False
        return 1, MAX

    lo1, lo2 = boundary("first")
    hi1, hi2 = boundary("last")
    if lo1 > hi2 and row.get("date_last_issue_online"):
        reasons.append("start follows end")
        lo1, hi2 = 1, MAX
        certain = False
    try:
        wall = wall_bounds(row.get("embargo_info"), today)
    except ValueError as exc:
        reasons.append(str(exc))
        wall = (1, today.toordinal())
        certain = False
    kind = row.get("publication_type").lower()
    if kind not in ("", "serial"):
        reasons.append(f"unrecognized publication_type: {kind}")
        certain = False
    if row.get("notes") or row.get("coverage_notes"):
        reasons.append("inspect free-text coverage notes")
        certain = False
    if row.get("coverage_depth").lower() not in DEPTHS:
        reasons.append("unknown coverage_depth")
        certain = False
    lo = max(window[0], wall[0])
    hi = min(window[1], wall[1])
    possible = max(lo, lo1), min(hi, hi2)
    definite = (max(lo, lo2), min(hi, hi1)) if certain else (1, 0)
    return possible, definite, reasons


EVIDENCE_COLS = ["old_definite", "old_possible", "new_definite", "new_possible"]
SEG_COLS = ["key", "publication_title", "issn", "coverage_depth", "status", "first", "last",
            *EVIDENCE_COLS, "days"]
REVIEW_COLS = ["key", "source_row", "publication_title", "reason"]
SOURCE_COLS = ["source_row", "file", "key", "fields_json"]


def segments(entries):
    events = defaultdict(list)
    for row, possible, definite in entries:
        for scope, (lo, hi) in (("possible", possible), ("definite", definite)):
            if lo <= hi:
                bucket = row.side + "_" + scope
                events[lo].append((bucket, row.line, True))
                events[hi + 1].append((bucket, row.line, False))
    cuts = sorted(events)
    active = {col: set() for col in EVIDENCE_COLS}
    for i, start in enumerate(cuts[:-1]):
        for bucket, line, add in events[start]:
            if add:
                active[bucket].add(line)
            else:
                active[bucket].remove(line)
        od, op, nd, np = active.values()
        if not (op or np):
            continue
        if od and nd:
            status = "unchanged"
        elif od and not np:
            status = "lost"
        elif nd and not op:
            status = "gained"
        else:
            status = "uncertain"
        yield [status, date.fromordinal(start).isoformat(), date.fromordinal(cuts[i+1]-1).isoformat(),
               *(",".join(map(str, sorted(v))) for v in active.values()), cuts[i+1]-start]


def reconcile(rows, metas, policy, today, window):
    changes, review, sources = [], [], []
    serials = []
    for row in rows:
        kind = row.get("publication_type").lower()
        if kind != "monograph":
            serials.append(row)
        else:
            review.append(["", row.ref, row.title, f"excluded publication_type: {kind}"])
            sources.append([row.ref, metas[row.side]["filename"], "", json.dumps(row.raw, ensure_ascii=False)])
    for key, group, flags in sorted(identities(serials, policy), key=lambda item: item[0]):
        titles = " | ".join(sorted({r.title for r in group if r.title}))
        identifiers = ",".join(sorted(set().union(*(r.identifiers for r in group))))
        by_depth = defaultdict(list)
        for row in group:
            possible, definite, notes = coverage(row, today, window)
            if flags:
                definite = (1, 0)
            source = [row.ref, metas[row.side]["filename"], key, json.dumps(row.raw, ensure_ascii=False)]
            sources.append(source)
            for field in ISSN_FIELDS:
                if row.get(field) and not issn(row.get(field)):
                    notes.append(f"invalid {field}: {row.get(field)}")
            if not row.title:
                notes.append("missing publication_title")
            for msg in flags + notes:
                review.append([key, row.ref, row.title, msg])
            depth = row.get("coverage_depth").lower()
            by_depth[depth if depth in DEPTHS else "*"].append((row, possible, definite))
        depths = sorted(set(by_depth) - {"*"}) or ["*"]
        for depth in depths:
            entries = by_depth[depth] + (by_depth["*"] if depth != "*" else [])
            for seg in segments(entries):
                changes.append([key, titles, identifiers, depth, *seg])
    return changes, sorted(review), sorted(sources, key=lambda s: (s[0].split(":")[0], int(s[0].split(":")[1])))


def write_tsv(path, fields, records):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(fields)
        writer.writerows(records)


def run(args):
    today, start, end = map(full_date, (args.as_of, args.start, args.end))
    if not start <= end <= today:
        raise ValueError("require start <= end <= as-of (historical inclusive window)")
    if args.out.exists():
        raise ValueError(f"output already exists: {args.out}; choose a new directory")
    old, old_meta = read_file(args.old, "old")
    new, new_meta = read_file(args.new, "new")
    metas = {"old": old_meta, "new": new_meta}
    changes, review, sources = reconcile(old + new, metas, args.identity, today, (start.toordinal(), end.toordinal()))
    counts = Counter(seg[4] for seg in changes)
    manifest = {"profile": "calendar-buckets-v1", "identity": args.identity, "as_of": str(today),
                "start": str(start), "end": str(end), "inputs": metas,
                "segments_by_status": dict(sorted(counts.items())), "review_items": len(review)}
    tmp = Path(tempfile.mkdtemp(prefix=".serialwall-", dir=args.out.parent))
    try:
        write_tsv(tmp/"intervals.tsv", SEG_COLS, changes)
        write_tsv(tmp/"review.tsv", REVIEW_COLS, review)
        write_tsv(tmp/"sources.tsv", SOURCE_COLS, sources)
        (tmp/"run.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+"\n", encoding="utf8")
        tmp.rename(args.out)
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)
    print(f"{args.out}: {len(changes)} segments, {len(review)} review items")
    print("  ".join(f"{s}={counts[s]}" for s in ("gained", "lost", "unchanged", "uncertain")))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("old", type=Path, help="earlier inventory (UTF-8 TSV)")
    parser.add_argument("new", type=Path, help="comparison inventory (UTF-8 TSV)")
    parser.add_argument("--identity", choices=["same-package", "issn"], required=True,
                        help="trust a common package title_id namespace or only shared ISSNs")
    for opt in ("as-of", "start", "end"):
        parser.add_argument("--"+opt, metavar="YYYY-MM-DD", required=True)
    parser.add_argument("--out", type=Path, required=True, help="new report directory; parent must exist")
    try:
        run(parser.parse_args())
    except (OSError, ValueError) as exc:
        print(f"serial-wall: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
