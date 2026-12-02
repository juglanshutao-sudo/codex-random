#!/usr/bin/env python3
"""Resolve ordered local timestamps against one compiled time-zone file."""
import argparse
import csv
import json
import sys
from contextlib import nullcontext

from tzif import OFFSET_BOUND, US, Zone, civil_us, load_bytes, stamp

COUNT_LIMIT = 1_000_000_000

def read_log(stream):
    reader = csv.reader(stream, strict=True)
    if next(reader, None) != ["event", "local"]:
        raise ValueError("CSV header must be event,local")
    rows = []
    for row in reader:
        if not row:
            continue
        if len(row) != 2 or not all(row):
            raise ValueError(f"CSV line {reader.line_num}: expected event and local")
        event, local = row
        try:
            value = civil_us(local)
        except ValueError as exc:
            raise ValueError(f"CSV line {reader.line_num}: {exc}") from None
        rows.append((event, local, value))
    if not rows:
        raise ValueError("log has no events")
    return rows

def solve(zone, rows, order):
    increasing = order == "strict"
    def precedes(a, b):
        return a < b if increasing else a <= b

    columns = []
    unknown = []
    for i, (_, _, local) in enumerate(rows):
        candidates, uncertain = zone.invert(local)
        columns.append(candidates)
        if uncertain:
            unknown.append(i + 1)

    # Reachable from the start, then reachable to the end. Their intersection
    # is exactly the candidates in at least one complete chronology.
    reachable = []
    first_failure = None
    prior_earliest = None
    previous = []
    counts = []
    uncertain_rows = set(unknown)
    for i, column in enumerate(columns):
        current = [c for c in column if not i or previous and precedes(previous[0].utc, c.utc)]
        reachable.append(current)
        # A coverage hole can enlarge this row's candidate set. Relax it to
        # all admissible offsets; failure even under relaxation proves none.
        if first_failure is None:
            if i + 1 in uncertain_rows:
                local = rows[i][2]
                low, high = local - OFFSET_BOUND*US, local + OFFSET_BOUND*US
                earliest = low if prior_earliest is None else max(low, prior_earliest + increasing)
                if earliest > high:
                    earliest = None
            else:
                earliest = next((c.utc for c in column if prior_earliest is None
                                 or precedes(prior_earliest, c.utc)), None)
            if earliest is None:
                first_failure = i
            else:
                prior_earliest = earliest

        # Sum predecessor path counts in UTC order, saturating one beyond
        # the reporting limit to keep long ambiguous logs inexpensive.
        new_counts = []
        pos = total = 0
        for candidate in current:
            while pos < len(previous) and precedes(previous[pos].utc, candidate.utc):
                total = min(COUNT_LIMIT + 1, total + counts[pos])
                pos += 1
            new_counts.append(total if i else 1)
        previous, counts = current, new_counts

    viable = [set() for _ in columns]
    if previous:
        viable[-1] = set(previous)
        for i in range(len(columns) - 2, -1, -1):
            upper = max(c.utc for c in viable[i + 1])
            viable[i] = {c for c in reachable[i] if precedes(c.utc, upper)}

    forks = [i+1 for i, v in enumerate(viable) if len(v) > 1]
    if first_failure is not None:
        status = "none"
    elif unknown:
        status = "unknown-coverage"
    else:
        status = "multiple" if forks else "unique"
    path_count = min(sum(counts), COUNT_LIMIT + 1)
    if status == "none":
        path_count = 0
    out = []
    for i, ((event, local, _), column) in enumerate(zip(rows, columns)):
        out.append({"row": i+1, "event": event, "local": local,
                    "candidates": [{"utc": stamp(c.utc), "offset_seconds": c.offset,
                                    "abbr": c.name, "source": c.source,
                                    "viable": (None if status == "unknown-coverage" else c in viable[i])} for c in column]})
    result = {"zone": zone.label, "file_sha256": zone.sha256, "tzif_version": zone.version,
              "explicit_transitions": len(zone.times), "posix_footer": zone.footer,
              "order": order, "status": status, "uncertain_rows": unknown,
              "paths": (None if status == "unknown-coverage" else
                        {"count": path_count, "exact": path_count <= COUNT_LIMIT}),
              "fork_rows": [] if unknown else forks, "events": out, "witnesses": []}
    if status in {"unique", "multiple"}:
        # The componentwise minimum and maximum viable paths are admissible:
        # all edges go upward in UTC under one monotone ordering relation.
        for name, choose in ([("earliest", min), ("latest", max)] if forks else [("only", min)]):
            result["witnesses"].append({"name": name, "utc": [stamp(choose(c.utc for c in v)) for v in viable]})
    if status == "none":
        i = first_failure
        result["conflict"] = {"row": i+1, "cause": "gap" if not columns[i] and i+1 not in uncertain_rows else "order",
                              "prior_reachable": [stamp(c.utc) for c in reachable[i-1]] if i else []}
    return result

def print_report(report):
    print(f"{report['status'].upper()}  |  {len(report['events'])} events  |  {report['order']}")
    print(f"Zone {report['zone']!r}  |  TZif v{report['tzif_version']}  |  {report['explicit_transitions']} explicit transitions")
    print(f"Rule after table: {report['posix_footer']!r}")
    if report["paths"] is not None:
        paths = report["paths"]
        prefix = "" if paths["exact"] else "at least "
        print(f"Admissible chronologies: {prefix}{paths['count']}")
    for e in report["events"]:
        options = []
        for c in e["candidates"]:
            mark = {True: "+", False: "-", None: "?"}[c["viable"]]
            options.append(f"{mark}{c['utc']} {c['abbr']!r} ({c['source']})")
        choices = "  ".join(options) or "no known UTC candidate"
        print(f"{e['row']:>4} {e['event']!r}  {e['local']}  {choices}")
    print("+ survives the full log    - excluded    ? incomplete coverage")
    for w in report["witnesses"]:
        print(f"{w['name']} chronology: " + " -> ".join(w["utc"]))
    if report["uncertain_rows"]:
        print("Time unspecified near row(s) " + ", ".join(map(str, report["uncertain_rows"])))
    if "conflict" in report:
        c = report["conflict"]
        print(f"First impossible prefix ends at row {c['row']} ({c['cause']}).")
        if c["prior_reachable"]:
            print("Reachable at previous row: " + ", ".join(c["prior_reachable"]))

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    location = parser.add_mutually_exclusive_group(required=True)
    location.add_argument("--zone", help="IANA key in local zoneinfo data")
    location.add_argument("--tzif", help="compiled TZif file, including archived snapshots")
    parser.add_argument("csv", help="CSV with event,local columns; use - for stdin")
    parser.add_argument("--order", choices=["strict", "nondecreasing"], default="strict")
    parser.add_argument("--json", action="store_true", help="emit a machine-readable report")
    args = parser.parse_args(argv)
    try:
        zone = Zone(*load_bytes(args.zone, args.tzif))
        stream = nullcontext(sys.stdin) if args.csv == "-" else open(args.csv, encoding="utf-8-sig", newline="")
        with stream as f:
            report = solve(zone, read_log(f), args.order)
        if args.json:
            print(json.dumps(report, ensure_ascii=True, indent=2))
        else:
            print_report(report)
        return {"unique": 0, "multiple": 1, "none": 3, "unknown-coverage": 4}[report["status"]]
    except (ValueError, OSError, csv.Error, OverflowError) as exc:
        print(f"lens: {exc}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    sys.exit(main())
