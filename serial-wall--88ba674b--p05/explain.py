"""Reopen a saved reconciliation and explain one title, coverage depth and calendar day."""
import argparse
import csv
from datetime import date
import json
from pathlib import Path

from serial_wall import EVIDENCE_COLS


def rows(folder, name):
    with (folder/name).open(encoding="utf-8", newline="") as stream:
        yield from csv.DictReader(stream, delimiter="\t")


def explain(folder, key, depth, day):
    manifest = json.loads((folder/"run.json").read_text())
    if manifest["profile"] != "calendar-buckets-v1":
        raise ValueError("unsupported reconciliation profile")
    if not date.fromisoformat(manifest["start"]) <= day <= date.fromisoformat(manifest["end"]):
        raise ValueError("date falls outside the saved reconciliation window")
    source = {r["source_row"]: r for r in rows(folder, "sources.tsv") if r["key"] == key}
    if not source:
        raise ValueError("title key absent from saved report")
    intervals = [r for r in rows(folder, "intervals.tsv") if r["key"] == key
                 and r["coverage_depth"] == depth and r["first"] <= day.isoformat() <= r["last"]]
    if len(intervals) > 1:
        raise ValueError("overlapping saved intervals for the same title and depth")
    interval = intervals[0] if intervals else None
    support = {}
    for column in EVIDENCE_COLS:
        side = column.split("_", 1)[0]
        ids = interval[column].split(",") if interval and interval[column] else []
        support[column] = [f"{side}:{number}" for number in ids]
    relevant = set().union(*support.values())
    if not relevant:
        # No archived segment for this date/depth. Show the title's source rows for inspection.
        relevant = set(source)
    reasons = {}
    for r in rows(folder, "review.tsv"):
        if r["source_row"] in relevant:
            reasons.setdefault(r["source_row"], []).append(r["reason"])
    evidence = {}
    for ref in sorted(relevant):
        if ref not in source:
            raise ValueError(f"archived interval refers to missing source row {ref}")
        r = source[ref]
        side = ref.split(":", 1)[0]
        evidence[ref] = {"filename": r["file"], "file_sha256": manifest["inputs"][side]["sha256"],
                         "fields": json.loads(r["fields_json"]), "review": reasons.get(ref, [])}
    return {"key": key, "coverage_depth": depth, "date": day.isoformat(), "as_of": manifest["as_of"],
            "status": interval["status"] if interval else "no_reported_segment",
            "period": [interval["first"], interval["last"]] if interval else None,
            "support": support, "source_rows": evidence}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("report", type=Path)
    cli.add_argument("key", help="exact identity key from intervals.tsv")
    cli.add_argument("depth", choices=["fulltext", "selected articles", "abstracts", "*"])
    cli.add_argument("day", type=date.fromisoformat)
    args = cli.parse_args()
    try:
        print(json.dumps(explain(args.report, args.key, args.depth, args.day), ensure_ascii=False, indent=2))
    except (OSError, ValueError, KeyError, csv.Error) as exc:
        cli.exit(2, f"error: {exc}\n")
