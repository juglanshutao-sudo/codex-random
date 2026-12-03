"""单舞决赛 Skating System 记分。Python 3.9+，仅用标准库。"""
import argparse
import csv
import io
from dataclasses import dataclass
import json
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path


class CardError(ValueError):
    """An input file cannot describe a complete final."""


@dataclass(frozen=True)
class CsvSource:
    path: Path
    data: bytes

    @classmethod
    def load(cls, path):
        try:
            return cls(Path(path), Path(path).read_bytes())
        except OSError as error:
            raise CardError(f"不能读取 {path} ({error})") from error


def records(path):
    snapshot = path if isinstance(path, CsvSource) else CsvSource.load(path)
    try:
        stream = io.StringIO(snapshot.data.decode("utf-8-sig"), newline="")
        reader = csv.reader(stream, strict=True)
        for row in reader:
            if not row:
                continue
            cells = [cell.strip() for cell in row]
            for cell in cells:
                if any(unicodedata.category(c) in ("Cc", "Cf") for c in cell):
                    raise CardError(f"{snapshot.path} 第 {reader.line_num} 行含控制字符")
            yield reader.line_num, cells
    except (UnicodeError, csv.Error) as error:
        raise CardError(f"不能读取 {snapshot.path} ({error})") from error


def unique_ids(items, label):
    if not items or any(not item for item in items):
        raise CardError(f"{label} 含空标识或为空")
    seen = set()
    for item in items:
        if item in seen:
            raise CardError(f"{label} 重复标识 {item}")
        seen.add(item)


def same_field(expected, actual, label):
    missing = set(expected) - set(actual)
    extra = set(actual) - set(expected)
    problems = []
    if missing:
        problems.append("缺少 " + ", ".join(sorted(missing)))
    if extra:
        problems.append("多出 " + ", ".join(sorted(extra)))
    if problems:
        raise CardError(label + "与名册不符，" + "，".join(problems))


def read_cards(roster_path, marks_path):
    roster = {}
    for line, (key, *items) in records(roster_path):
        if key not in ("event", "judges", "couples") or key in roster:
            raise CardError(f"名册第 {line} 行字段无效或重复 ({key})")
        unique_ids(items, "名册 " + key)
        roster[key] = items
    same_field(("event", "judges", "couples"), roster, "名册字段")
    if len(roster["event"]) != 1:
        raise CardError("event 需要一个赛事名称，包含逗号时请用双引号括起")
    couples, judges = roster["couples"], roster["judges"]
    ranks = {str(rank): rank for rank in range(1, len(couples) + 1)}
    raw = iter(records(marks_path))
    _, header = next(raw, (0, []))
    if not header or header[0] != "couple":
        raise CardError("票表首行应为 couple 和各裁判标识")
    columns = header[1:]
    unique_ids(columns, "票表裁判栏")
    same_field(judges, columns, "票表裁判")
    indices = [columns.index(judge) for judge in judges]
    registered = set(couples)
    marks = {}
    for line, (bib, *cells) in raw:
        if bib not in registered or bib in marks:
            raise CardError(f"票表第 {line} 行选手 {bib!r} 未登记或重复")
        if len(cells) != len(judges):
            raise CardError(f"票表第 {line} 行选手 {bib} 应有 {len(judges)} 票，实有 {len(cells)}")
        for judge, cell in zip(columns, cells):
            if cell not in ranks:
                raise CardError(f"票表第 {line} 行裁判 {judge} 给 {bib} 的名次 {cell!r} 应为 1 至 {len(couples)} 的整数")
        marks[bib] = [ranks[cells[index]] for index in indices]
    same_field(couples, marks, "票表选手")
    for index, judge in enumerate(judges):
        by_rank = defaultdict(list)
        for bib in couples:
            by_rank[marks[bib][index]].append(bib)
        for rank, bibs in by_rank.items():
            if len(bibs) > 1:
                raise CardError(f"裁判 {judge} 重复给出第 {rank} 名，涉及选手 " + ", ".join(bibs))
    return roster["event"][0], judges, {bib: marks[bib] for bib in couples}


def count_votes(field, marks, threshold):
    figures = {}
    for bib in field:
        votes = [vote for vote in marks[bib] if vote <= threshold]
        figures[bib] = {"count": len(votes), "sum": sum(votes)}
    return figures


def rank_majorities(qualified, threshold, marks, ledger):
    """Each earlier bucket keeps its relative position during later comparisons."""
    groups = [qualified]
    for limit in range(threshold, len(marks) + 1):
        if all(len(group) == 1 for group in groups):
            break
        refined = []
        for group in groups:
            if len(group) == 1:
                refined.append(group)
                continue
            figures = count_votes(group, marks, limit)
            buckets = defaultdict(list)
            for bib, tally in figures.items():
                buckets[-tally["count"], tally["sum"]].append(bib)
            ordered = [buckets[key] for key in sorted(buckets)]
            ledger.append({"action": "compare", "threshold": limit, "tallies": figures,
                           "ordered_groups": ordered})
            refined.extend(ordered)
        groups = refined
    return groups


def score(event, judges, marks):
    quorum = len(judges) // 2 + 1
    waiting = list(marks)
    position = 1
    placements, ledger = [], []
    for threshold in range(1, len(marks) + 1):
        if not waiting:
            break
        figures = count_votes(waiting, marks, threshold)
        qualified = [bib for bib, tally in figures.items() if tally["count"] >= quorum]
        ledger.append({"action": "column", "next_position": position, "threshold": threshold,
                       "tallies": figures, "qualified": qualified})
        if not qualified:
            continue
        for group in rank_majorities(qualified, threshold, marks, ledger):
            last = position + len(group) - 1
            mean = (position + last) / 2 if (position + last) % 2 else (position + last) // 2
            award = {"bibs": group, "first": position, "last": last, "mark": mean}
            placements.append(award)
            ledger.append({"action": "award", **award})
            position = last + 1
        finished = set(qualified)
        waiting = [bib for bib in waiting if bib not in finished]
    return {"version": 1, "event": event, "judges": judges, "majority": quorum,
            "marks": marks, "placements": placements, "ledger": ledger}


def award_line(row):
    span = str(row["first"]) if row["first"] == row["last"] else f'{row["first"]}–{row["last"]}'
    note = "（并列，取所占席位的平均）" if row["first"] != row["last"] else ""
    return f'席位 {span}  记分 {row["mark"]}{note}  选手 {", ".join(row["bibs"])}'


def text_report(result):
    print(result["event"])
    print(f'{len(result["marks"])} 对选手，{len(result["judges"])} 位裁判，多数门槛 {result["majority"]} 票')
    print("\n最终名次")
    for row in result["placements"]:
        print(award_line(row))
    print("\n裁判原票（列按名册顺序）")
    print("选手", *result["judges"], sep="\t")
    for bib, votes in result["marks"].items():
        print(bib, *votes, sep="\t")
    print("\n逐步裁决（表内数值依次为票数 / 票中名次和）")
    for number, step in enumerate(result["ledger"], 1):
        if step["action"] == "award":
            print(f'{number:02}  分配  {award_line(step)}')
            continue
        limit = step["threshold"]
        counts = "  ".join(f'{bib}={t["count"]}/{t["sum"]}' for bib, t in step["tallies"].items())
        if step["action"] == "column":
            print(f'{number:02}  检查前 {limit} 名票，待分席位 {step["next_position"]}  {counts}')
            qualified = step["qualified"]
            print("    达多数：" + ", ".join(qualified) if qualified else "    均未过半，扩大名次范围（规则 8）")
        else:
            order = " > ".join("、".join(group) for group in step["ordered_groups"])
            print(f'{number:02}  比较前 {limit} 名票  {counts}')
            print(f'    票多优先，同票取和小者（规则 6、7）  {order}')


def main(argv=None):
    parser = argparse.ArgumentParser(description="复核单舞决赛裁判票，打印最终名次、原票及逐步裁决。")
    parser.add_argument("roster", help="场次名册 CSV")
    parser.add_argument("marks", help="选手 × 裁判序位 CSV")
    parser.add_argument("--format", choices=("text", "json"), default="text", help="输出格式")
    parser.add_argument("--compare", metavar="NEW_MARKS", help="在同一名册下复核更正后的另一张有效票表")
    args = parser.parse_args(argv)
    try:
        roster = CsvSource.load(args.roster)
        original = CsvSource.load(args.marks)
        result = score(*read_cards(roster, original))
        if args.compare:
            from corrections import compare, text_comparison
            revised = CsvSource.load(args.compare)
            other = score(*read_cards(roster, revised))
            result = compare(result, other, roster, original, revised)
    except CardError as error:
        print(f"输入错误：{error}", file=sys.stderr)
        return 2
    if args.format == "json":
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif args.compare:
        text_comparison(result)
    else:
        text_report(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
