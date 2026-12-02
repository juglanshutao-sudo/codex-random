#!/usr/bin/env python3
"""Compare Sphinx v2 objects.inv files for a documentation release."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

from sarif import sarif_report
from inventory import InputError, Inventory, OBJECT_TYPE, read_inventory


STATES = ("removed", "absent", "moved", "added", "unchanged")


def read_watch(path):
    watches = defaultdict(list)
    try:
        with path.open(encoding="utf-8-sig") as source:
            for number, raw in enumerate(source, 1):
                line = raw.rstrip("\r\n")
                if not line.strip() or line.lstrip().startswith("#"):
                    continue
                fields = [item.strip() for item in line.split("\t")]
                if (len(fields) not in (2, 3) or not all(fields)
                        or not OBJECT_TYPE.fullmatch(fields[0])):
                    raise InputError(f"{path}:{number}: expected TYPE<TAB>NAME[<TAB>CONSUMER]")
                watches[(fields[0], fields[1])].append({
                    "line": number, "consumer": fields[2] if len(fields) == 3 else None,
                })
    except (UnicodeError, OSError) as exc:
        raise InputError(f"{path}: cannot read watch list ({exc})") from exc
    if not watches:
        raise InputError(f"{path}: watch list is empty")
    return watches


def state(before, after):
    if before is None:
        return "absent" if after is None else "added"
    if after is None:
        return "removed"
    return "unchanged" if before == after else "moved"


def compare(old: Inventory, new: Inventory, watch=None, fail_on="loss"):
    old_keys, new_keys = old.entries.keys(), new.entries.keys()
    additions = defaultdict(list)
    for kind, name in sorted(new_keys - old_keys):
        uri = new.entries[(kind, name)]
        if uri:
            additions[(kind, uri)].append(name)

    counts = Counter()
    results = []
    blockers = 0
    keys = old_keys | new_keys if watch is None else watch.keys()
    for kind, name in sorted(keys):
        key = (kind, name)
        before, after = old.entries.get(key), new.entries.get(key)
        status = state(before, after)
        counts[status] += 1
        blocking = (fail_on != "never" and
                    (status in ("removed", "absent") or
                     (fail_on == "loss-or-move" and status == "moved")))
        blockers += int(blocking)
        if watch is None and status == "unchanged":
            continue
        hints = additions.get((kind, before), []) if status == "removed" else []
        results.append(dict(type=kind, name=name, status=status, before=before,
                            after=after, blocking=blocking, same_uri_additions=hints,
                            watches=[] if watch is None else watch[key]))
    return {"schema": 1, "old": old.metadata(), "new": new.metadata(),
            "scope": "inventory" if watch is None else "watch", "fail_on": fail_on,
            "counts": {s: counts[s] for s in STATES}, "blockers": blockers,
            "results": results}


def display(value):
    return json.dumps(value, ensure_ascii=False)


def render(report):
    out = []
    for label in ("old", "new"):
        inv = report[label]
        out.append(f"{label:>3}  {display(inv['project'])} {display(inv['version'])}"
                   f"  ({inv['entries']} targets)")
    counts = "  ".join(f"{key}={n}" for key, n in report["counts"].items())
    out.append(f"{report['scope']}  {counts}  blockers={report['blockers']}")
    for row in report["results"]:
        prefix = "!" if row["blocking"] else " "
        out.append(f"{prefix} {row['status']:9} {row['type']} {display(row['name'])}")
        for key in ("before", "after"):
            if row[key] is not None:
                out.append(f"    {key:6} {display(row[key])}")
        hints = row["same_uri_additions"]
        if hints:
            out.append("    possible replacement(s), same target: " +
                       ", ".join(display(name) for name in hints))
        for w in row["watches"]:
            label = display(w["consumer"]) if w["consumer"] else "(unlabelled)"
            out.append(f"    watch line {w['line']}  {label}")
    return "\n".join(out)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("old", type=Path, help="baseline objects.inv")
    parser.add_argument("new", type=Path, help="candidate objects.inv")
    parser.add_argument("--watch", type=Path, help="UTF-8 TSV of exact inventory keys")
    parser.add_argument("--format", choices=["text", "json", "sarif"], default="text")
    parser.add_argument("--fail-on", choices=["loss", "loss-or-move", "never"], default="loss")
    parser.add_argument("--allow-project-change", action="store_true",
                        help="allow different Project headers")
    args = parser.parse_args(argv)
    try:
        old, new = read_inventory(args.old), read_inventory(args.new)
        if old.project != new.project and not args.allow_project_change:
            raise InputError(f"project mismatch: {old.project!r} / {new.project!r}; "
                             "pass --allow-project-change to compare deliberately")
        watch = None if args.watch is None else read_watch(args.watch)
        report = compare(old, new, watch, args.fail_on)
    except InputError as exc:
        if args.format == "json":
            print(json.dumps({"schema": 1, "error": str(exc)}, ensure_ascii=False))
        else:
            print(f"inv-delta: {exc}", file=sys.stderr)
        return 2
    if args.format == "text":
        print(render(report))
    else:
        document = sarif_report(report, args.new, args.watch) if args.format == "sarif" else report
        print(json.dumps(document, ensure_ascii=False, indent=2))
    return int(report["blockers"] > 0)


if __name__ == "__main__":
    raise SystemExit(main())
