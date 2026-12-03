"""Independent audit of a skating.py v1 ledger against external adjudicator cards.

The quorum-th smallest mark gives each entrant's first majority level. A full
lexicographic profile then fixes its order within that cohort, including ties.
Only CSV intake is shared with the scoring program.
"""
import argparse
import itertools
import json
import sys
from pathlib import Path

from skating import CardError, read_cards


class Difference(Exception):
    def __init__(self, path, expected, actual):
        self.issue = {"path": path, "expected": expected, "actual": actual}


def match(expected, actual, path):
    if type(actual) is not type(expected):
        raise Difference(path, expected, actual)
    if isinstance(expected, dict):
        for key, value in expected.items():
            field = f"{path}.{key}"
            if key not in actual:
                raise Difference(field, value, "（缺项）")
            match(value, actual[key], field)
        for key in actual.keys() - expected.keys():
            raise Difference(f"{path}.{key}", "（无此项）", actual[key])
    elif isinstance(expected, list):
        for i, (a, b) in enumerate(zip(expected, actual)):
            match(a, b, f"{path}[{i}]")
        if len(expected) != len(actual):
            raise Difference(f"{path}.length", len(expected), len(actual))
    elif expected != actual:
        raise Difference(path, expected, actual)


def unique_object(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise CardError(f"账本 JSON 含重复字段 {key!r}")
        value[key] = item
    return value


def read_report(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object)
    except (OSError, ValueError, RecursionError) as error:
        raise CardError(f"不能读取账本 {path} ({error})") from error


def profiles(marks, majority):
    """One sortable profile per entrant, calculated from a rank histogram."""
    n = len(marks)
    crossing, series = {}, {}
    for bib, row in marks.items():
        crossing[bib] = sorted(row)[majority - 1]
        histogram = [0] * (n + 1)
        for rank in row:
            histogram[rank] += 1
        count = total = 0
        series[bib] = [(0, 0)]
        for limit in range(1, n + 1):
            count += histogram[limit]
            total += limit * histogram[limit]
            series[bib].append((-count, total))
    return crossing, series


def tallies(group, series, limit):
    return {bib: {"count": -series[bib][limit][0], "sum": series[bib][limit][1]} for bib in group}


def grouped(members, key):
    # Python's sort is stable. Entrants within the same comparison prefix
    # retain the order of the official roster.
    ordered = sorted(members, key=key)
    return [list(items) for _, items in itertools.groupby(ordered, key=key)]


def expected_report(event, judges, marks):
    majority = len(judges) // 2 + 1
    crossing, series = profiles(marks, majority)
    n = len(marks)
    placements, ledger = [], []
    place = 1
    for limit in range(1, max(crossing.values()) + 1):
        field = [bib for bib in marks if crossing[bib] >= limit]
        cohort = [bib for bib in field if crossing[bib] == limit]
        ledger.append({"action": "column", "next_position": place, "threshold": limit,
                       "tallies": tallies(field, series, limit), "qualified": cohort})
        for depth in range(limit, n + 1):
            prefixes = grouped(cohort, lambda b: series[b][limit:depth])
            unresolved = [part for part in prefixes if len(part) > 1]
            if not unresolved:
                break
            for part in unresolved:
                ledger.append({"action": "compare", "threshold": depth, "tallies": tallies(part, series, depth),
                               "ordered_groups": grouped(part, lambda b: series[b][depth])})
        for part in grouped(cohort, lambda b: series[b][limit:]):
            end = place + len(part) - 1
            total = sum(range(place, end + 1))
            mark, remainder = divmod(total, len(part))
            if remainder:
                mark = total / len(part)
            award = {"bibs": part, "first": place, "last": end, "mark": mark}
            placements.append(award)
            ledger.append({"action": "award", **award})
            place = end + 1
    return {"version": 1, "event": event, "judges": judges, "majority": majority, "marks": marks,
            "ledger": ledger, "placements": placements}


def witness(bib, judges, marks, ledger):
    rows = []
    for step, entry in enumerate(ledger, 1):
        if bib not in entry.get("tallies", {}):
            continue
        limit = entry["threshold"]
        votes = [{"judge": j, "mark": v} for j, v in zip(judges, marks[bib]) if v <= limit]
        rows.append({"step": step, "action": entry["action"], "threshold": limit,
                     "votes": votes, "count": len(votes), "sum": sum(v["mark"] for v in votes)})
    return rows


def audit(cards, recorded, bib=None):
    event, judges, marks = cards
    if bib is not None and bib not in marks:
        raise CardError(f"名册没有选手 {bib!r}")
    expected = expected_report(event, judges, marks)
    ledger = expected["ledger"]
    answer = {"event": event, "valid": True, "steps": len(ledger), "majority": expected["majority"],
              "placements": expected["placements"]}
    if bib is not None:
        answer["bib"] = bib
        answer["witness"] = witness(bib, judges, marks, ledger)
    try:
        match(expected, recorded, "report")
    except Difference as difference:
        answer["valid"] = False
        answer["difference"] = difference.issue
    return answer


def display(answer):
    print(answer["event"] + " · 裁决审计")
    if answer["valid"]:
        print(f'复核相符  多数 {answer["majority"]}，全部 {answer["steps"]} 步与外部原票吻合')
    else:
        issue = answer["difference"]
        print(f'复核不符  首处差异 {issue["path"]}')
        print("  原票回算", json.dumps(issue["expected"], ensure_ascii=False))
        print("  存档记载", json.dumps(issue["actual"], ensure_ascii=False))
    print("原票独立名次  " + " / ".join("、".join(a["bibs"]) + f'（{a["mark"]}）' for a in answer["placements"]))
    if "bib" in answer:
        print("选手 " + answer["bib"] + " 的入围裁判票")
        for row in answer["witness"]:
            votes = " ".join(f'{v["judge"]}={v["mark"]}' for v in row["votes"]) or "无"
            print(f'  第 {row["step"]} 步 前 {row["threshold"]} 名  {row["count"]} 票 和 {row["sum"]}  {votes}')


def main(argv=None):
    parser = argparse.ArgumentParser(description="使用外部原票独立核对单舞 JSON 账本、裁决与席位。")
    parser.add_argument("roster", help="场次名册 CSV")
    parser.add_argument("marks", help="独立留存的原票 CSV")
    parser.add_argument("report", help="待核对的计分 JSON 账本")
    parser.add_argument("--bib", help="显示此背号在每一步入围的裁判及其原票")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    args = parser.parse_args(argv)
    try:
        answer = audit(read_cards(args.roster, args.marks), read_report(args.report), args.bib)
    except CardError as error:
        print(f"输入错误：{error}", file=sys.stderr)
        return 2
    if args.format == "json":
        print(json.dumps(answer, ensure_ascii=False, indent=2))
    else:
        display(answer)
    return 0 if answer["valid"] else 1


if __name__ == "__main__":
    sys.exit(main())
