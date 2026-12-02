#!/usr/bin/env python3
"""Reboot after a first power cut, append a fresh event, and cut power again."""
import argparse
from collections import Counter
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import sys

from journal import Nor, payload_bytes, plan
from ledger import POLICIES, WINDOWS, cuts, load_trace, staged_output, summary_print

FIELDS = ("first_append", "first_cut", "first_image", "first_window", "equivalent_first_cuts",
          "second_append", "second_cut", "operation", "address", "prefix_bytes", "call_bytes",
          "acknowledged", "before", "after", "observed", "ok")


def second_history(events, first, replacement):
    if not first.row["ok"]:
        raise ValueError("first cut already violates its window; no admissible recovery baseline")
    advanced = first.row["observed"] == first.row["after"]
    count = first.row["append"] if advanced else first.row["append"] - 1
    return list(events[:count]) + [replacement], "advanced" if advanced else "prior"


def second_rows(g, events, first, replacement, adapter, equivalent):
    history, window = second_history(events, first, replacement)
    common = dict(first_append=first.row["append"], first_cut=first.row["cut"],
                  first_image=hashlib.sha256(first.image).hexdigest(), first_window=window,
                  equivalent_first_cuts=equivalent)
    for branch in cuts(Nor(g, first.image), history, len(history), adapter):
        row = dict(branch.row)
        row["second_append"] = row.pop("append")
        row["second_cut"] = row.pop("cut")
        yield {**common, **row}, branch.image


def sweep(g, events, args):
    media = Nor(g)
    totals = Counter()
    first_violation = None
    with staged_output(args.output, "wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as compressed:
            with io.TextIOWrapper(compressed, encoding="utf-8", newline="") as text:
                writer = csv.DictWriter(text, FIELDS, lineterminator="\n")
                writer.writeheader()
                for number in range(1, len(events) + 1):
                    if args.append and number != args.append:
                        for op in plan(media, events[number - 1], args.adapter):
                            media.apply(op)
                        continue
                    groups = {}
                    for first in cuts(media, events, number, args.adapter):
                        totals["first_cuts"] += 1
                        if not first.row["ok"]:
                            totals["invalid_first_cuts"] += 1
                            continue
                        if first.image not in groups:
                            groups[first.image] = [first, 0]
                        groups[first.image][1] += 1
                    totals["first_images"] += len(groups)
                    for first, equivalent in groups.values():
                        for row, _ in second_rows(g, events, first, args.next, args.adapter, equivalent):
                            totals["second_cuts"] += 1
                            if not row["ok"]:
                                totals["invalid_second_cuts"] += 1
                                if first_violation is None:
                                    first_violation = row.copy()
                            for key in WINDOWS:
                                row[key] = json.dumps(row[key], ensure_ascii=False, separators=(",", ":"))
                            writer.writerow(row)
    report = {key: totals[key] for key in (
        "first_cuts", "invalid_first_cuts", "first_images", "second_cuts", "invalid_second_cuts")}
    summary_print(dict(adapter=args.adapter, replacement=args.next, first_append=args.append or "all",
                       **report, first_second_violation=first_violation))
    return int(bool(totals["invalid_first_cuts"] or totals["invalid_second_cuts"]))


def replay(g, events, args):
    media = Nor(g)
    for event in events[:args.append - 1]:
        for op in plan(media, event, args.adapter):
            media.apply(op)
    for first in cuts(media, events, args.append, args.adapter):
        if first.row["cut"] != args.first_cut:
            continue
        for row, image in second_rows(g, events, first, args.next, args.adapter, None):
            if row["second_cut"] == args.second_cut:
                if args.image:
                    with staged_output(args.image, "wb") as handle:
                        handle.write(image)
                row.pop("equivalent_first_cuts")
                summary_print(dict(**row, second_image=hashlib.sha256(image).hexdigest()))
                return int(not row["ok"])
        raise ValueError(f"second cut must be 0..{row['second_cut']}")
    raise ValueError(f"first cut must be 0..{first.row['cut']}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="mode", required=True)
    for cmd in ("sweep", "replay"):
        action = commands.add_parser(cmd)
        action.add_argument("trace", type=Path)
        action.add_argument("--adapter", choices=POLICIES, default=POLICIES[0])
        action.add_argument("--next", required=True, help="fresh event issued after the first reboot")
        action.add_argument("--append", required=cmd == "replay", type=int,
                            help="first append index, 1-based (sweep defaults to all)")
        if cmd == "sweep":
            action.add_argument("--output", type=Path, required=True, help="destination .csv.gz")
        else:
            action.add_argument("--first-cut", type=int, required=True)
            action.add_argument("--second-cut", type=int, required=True)
            action.add_argument("--image", type=Path, help="export the raw twice-interrupted image")
    args = parser.parse_args(argv)
    try:
        g, events = load_trace(args.trace)
        payload_bytes(args.next)
        if args.append is not None and not 1 <= args.append <= len(events):
            raise ValueError(f"--append must be 1..{len(events)}")
        destination = getattr(args, "output", None) or getattr(args, "image", None)
        if destination and destination.exists() and destination.samefile(args.trace):
            raise ValueError("destination points to the input trace")
        if args.mode == "replay":
            return replay(g, events, args)
        return sweep(g, events, args)
    except (ValueError, OSError) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    sys.exit(main())
