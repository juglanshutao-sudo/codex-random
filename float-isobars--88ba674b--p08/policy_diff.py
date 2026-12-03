"""Compare decisions in two saved analyses of the same input profiles and pressure levels."""
import argparse
import csv
import json
from pathlib import Path
import sys


def index(report):
    indexed = {}
    for pair in report["pairs"]:
        for row in pair["rows"]:
            key = (pair["before"], pair["after"], row["parameter"], row["pressure"])
            if key in indexed:
                raise ValueError("duplicate report key")
            indexed[key] = row
    return indexed


def compare_reports(a, b, out):
    if [s["sha256"] for s in a["sources"]] != [s["sha256"] for s in b["sources"]]:
        raise ValueError("input file digests differ between reports")
    old, new = index(a), index(b)
    if old.keys() != new.keys():
        raise ValueError("reports must cover the same profiles, parameters and pressure levels")
    writer = csv.writer(out, delimiter="\t", lineterminator="\n")
    writer.writerow(["first_profile","next_profile","param","dbar","change","old_delta","new_delta",
                     "old_first","new_first","old_next","new_next"])
    for key, left in old.items():
        right = new[key]
        prev, now = left["delta"], right["delta"]
        states = [r[side]["status"] for side in ("before","after") for r in (left,right)]
        if prev is None and now is not None:
            change = "available"
        elif prev is not None and now is None:
            change = "withheld"
        elif prev != now:
            change = "value_changed"
        elif states[0] != states[1] or states[2] != states[3]:
            change = "reason_changed"
        else:
            change = "unchanged"
        writer.writerow([*key,change,prev,now,*states])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("old", type=Path)
    cli.add_argument("new", type=Path)
    args = cli.parse_args()
    try:
        compare_reports(*(json.loads(p.read_text()) for p in (args.old,args.new)), sys.stdout)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        cli.exit(2, f"error: {exc}\n")
