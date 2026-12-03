"""Reopen both source ZIPs and verify one numbered agenda entry."""
import argparse
import json
import re
import sys
from pathlib import Path

from .diff import compare
from .reader import load_package


def verify_entry(report, entry, *, old=None, new=None):
    match = re.fullmatch(r"([CF])([1-9][0-9]*)", entry.upper())
    if match is None:
        raise ValueError("use an agenda entry such as C1 (change) or F1 (finding)")
    if report["format_version"] != 1:
        raise ValueError("unsupported changes.json format_version")
    group = "changes" if match[1] == "C" else "findings"
    index = int(match[2]) - 1
    if index >= len(report[group]):
        raise ValueError(f"{entry}: no such entry in this report")
    expected = report[group][index]
    old = Path(report["old_package"]) if old is None else Path(old)
    new = Path(report["new_package"]) if new is None else Path(new)
    # Parse both complete inventories before checking absence or filtering.
    before = load_package(old)
    after = load_package(new)
    guid = expected["topic_guid"]
    refreshed = compare({guid: before[guid]} if guid in before else {},
                        {guid: after[guid]} if guid in after else {})
    if expected not in refreshed[group]:
        raise ValueError(f"{entry} {guid}: evidence differs; check package order/versions "
                         "or generate a new agenda for these exports")
    return {
        "verified_entry": entry.upper(), "old_package": str(old), "new_package": str(new),
        "old_topic_present": guid in before, "new_topic_present": guid in after, "evidence": expected,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="复核议程中的某行及其两份来源包")
    parser.add_argument("report", type=Path, help="结果目录内的 changes.json")
    parser.add_argument("entry", help="Markdown 行号，例如 C1（变化）或 F1（待核查）")
    parser.add_argument("--old", type=Path, help="旧包移动后的文件名")
    parser.add_argument("--new", type=Path, help="新包移动后的文件名")
    args = parser.parse_args(argv)
    try:
        report = json.loads(args.report.read_text(encoding="utf-8"))
        result = verify_entry(report, args.entry, old=args.old, new=args.new)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        print(f"bcf-rounds.trace: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
