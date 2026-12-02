#!/usr/bin/env python3
"""Check the same finite-trace contract independently for each interleaved request or session."""
import argparse
import json
from pathlib import Path
import sys

from lantern import analyze, unique_fields


def grouped(formula, rows, proof=False):
    if not isinstance(rows, list) or not rows:
        raise ValueError("input must be a nonempty array of keyed events")
    streams = {}
    for position, row in enumerate(rows):
        if not isinstance(row, dict) or not isinstance(row.get("key"), str) or not row["key"].strip():
            raise ValueError(f"source event {position} needs a nonempty string key")
        key = row["key"]
        events, indices = streams.setdefault(key, ([], []))
        events.append({k: v for k, v in row.items() if k != "key"})
        indices.append(position)
    reports = []
    for key, (events, indices) in streams.items():
        try:
            result = analyze(formula, events, proof=proof)
        except ValueError as exc:
            raise ValueError(f"partition {key!r} (source positions {indices}): {exc}") from exc
        reasons = []
        for step in result["explanation"]:
            reasons.append(dict(step, source_at=indices[step["at"]], source_focus=indices[step["focus"]]))
        reports.append(dict(key=key, source_indices=indices, value=result["value"], explanation=reasons))
    return {"formula": formula, "source_events": len(rows), "passed": all(r["value"] for r in reports),
            "subformulas": result["subformulas"], "partitions": reports}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("formula")
    p.add_argument("trace", help="JSON file or - for stdin")
    p.add_argument("--proof", action="store_true", help="include full location evidence per partition")
    p.add_argument("--json", action="store_true")
    args = p.parse_args()
    try:
        raw = sys.stdin.read() if args.trace == "-" else Path(args.trace).read_text(encoding="utf-8")
        report = grouped(args.formula, json.loads(raw, object_pairs_hook=unique_fields), args.proof)
    except (OSError, ValueError, RecursionError) as exc:
        p.exit(2, f"input error: {exc}\n")
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        for group in report["partitions"]:
            focus = group["explanation"][0]["source_focus"]
            print(f"{'PASS' if group['value'] else 'FAIL'} {group['key']!r}: {len(group['source_indices'])} events, source focus {focus}")
    return int(not report["passed"])


if __name__ == "__main__":
    sys.exit(main())
