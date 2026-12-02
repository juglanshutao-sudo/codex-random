#!/usr/bin/env python3
"""将 IOF 3.0 个人赛累计打卡时间导出为可复核的分段表。"""
import argparse
import csv
import hashlib
import io
import json
import os
import re
import sys
import tempfile
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation, localcontext
from pathlib import Path
from xml.etree import ElementTree as ET

NS = {"": "http://www.orienteering.org/datastandard/3.0"}
RESULT_STATUSES = set("""OK Finished MissingPunch Disqualified DidNotFinish Active Inactive
    OverTime SportingWithdrawal NotCompeting Moved MovedUp DidNotStart DidNotEnter Cancelled""".split())
VOID = {"Invalidated", "InvalidatedNoFee"}
FIELDS = """event list_status class_name class_status race race_status course_id course fork runner bib result_status
    kind leg from_control to_control elapsed_s rank n median_s delta_s reason
    peer_n peer_median_s peer_delta_s punch_status source_time finish_basis finish_clock_s timing_note source_ref file_sha256""".split()
NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[Ee][+-]?[0-9]+)?\Z")


class InputError(ValueError):
    pass


def value(node, path):
    if node is None:
        return ""
    return (node.findtext(path, default="", namespaces=NS) or "").strip()


def seconds(raw):
    if not raw:
        return None, "time_absent"
    if not NUMBER.fullmatch(raw):
        return None, "time_invalid"
    try:
        number = Decimal(raw)
        # IOF uses xsd:double. Keep signed-zero, exponent and fractional inputs safe
        # for exact decimal arithmetic on realistic split times.
        if number < 0 or number.adjusted() > 308 or number.adjusted() < -324:
            return None, "time_invalid"
        return number, ""
    except InvalidOperation:
        return None, "time_invalid"


@dataclass(frozen=True)
class Punch:
    index: int
    code: str
    status: str
    raw: str


def punches(result, reference):
    items = []
    for i, node in enumerate(result.findall("SplitTime", NS), 1):
        code = value(node, "ControlCode")
        status = node.get("status", "OK")
        if not code or status not in ("OK", "Missing", "Additional"):
            raise InputError(f"{reference}/S{i}: 缺少控制点编号或打卡状态无效 ({status})")
        items.append(Punch(i, code, status, value(node, "Time")))
    return items


def race_number(node):
    raw = node.get("raceNumber", "1")
    if not re.fullmatch(r"[+]?[0-9]+", raw) or len(raw) > 12 or int(raw) < 1:
        raise InputError(f"raceNumber 应为正整数，收到 {raw!r}")
    return int(raw)


CLOCK = re.compile(r"([0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2})(\.[0-9]+)?(Z|[+-][0-9]{2}:[0-9]{2})?\Z")


def clock_parts(raw):
    match = CLOCK.fullmatch(raw)
    if not match:
        raise ValueError("clock syntax")
    main, fraction, zone = match.groups()
    # Separate the fraction: datetime would truncate a sub-microsecond mark.
    stamp = datetime.fromisoformat(main + ("+00:00" if zone == "Z" else zone or ""))
    return stamp, Decimal(fraction or "0")


def finish_timing(result):
    raw = value(result, "Time")
    reported, issue = seconds(raw)
    start, finish = value(result, "StartTime"), value(result, "FinishTime")
    if not (start and finish):
        return reported, issue, "result_time", None, None
    try:
        before, f1 = clock_parts(start)
        after, f2 = clock_parts(finish)
        diff = after - before
        clock = Decimal(diff.days * 86400 + diff.seconds) + f2 - f1
        if clock < 0:
            raise ValueError("negative clock")
    except (ValueError, TypeError, OverflowError):
        return None, "finish_clocks_invalid", "clock_pair", None, None
    note = None
    if reported is not None and reported != clock:
        note = "reported_total_differs"
    elif raw and issue:
        note = "reported_total_invalid"
    return clock, "", "clock_pair", clock, note


def leg_rows(base, result, reference, items):
    blank = dict.fromkeys(FIELDS)
    blank.update(base, n=0, peer_n=0)
    total_raw = value(result, "Time")
    total, total_issue, basis, clock, note = finish_timing(result)
    finish_ref = reference + ("/StartTime+FinishTime" if basis == "clock_pair" else "/Time")
    finish_fields = dict(finish_basis=basis, finish_clock_s=clock, timing_note=note,
                         source_time=total_raw or None, source_ref=finish_ref)
    previous = high_water = Decimal(0)
    previous_code = "START"
    position = 0
    for punch in items:
        row = dict(blank, to_control=punch.code, source_ref=f"{reference}/S{punch.index}",
                   punch_status=punch.status, source_time=punch.raw or None)
        if punch.status == "Additional":
            yield dict(row, kind="additional", reason="additional_punch")
            continue
        position += 1
        elapsed, issue = seconds(punch.raw)
        if punch.status == "Missing":
            issue = "missing_punch"
        elif not issue and elapsed < high_water:
            issue = "clock_reversed"
        elif not issue and total is not None and elapsed > total:
            issue = "after_finish"
        if issue:
            elapsed = None
        else:
            high_water = elapsed
        duration = None
        if elapsed is not None and previous is not None:
            duration = elapsed - previous
        elif not issue:
            issue = "previous_unavailable"
        yield dict(row, kind="leg", leg=position, from_control=previous_code,
                   elapsed_s=duration, reason=issue or None)
        previous, previous_code = elapsed, punch.code

    if not position:
        yield dict(blank, kind="result", reason="no_course_splits", **finish_fields)
        return

    finish_issue = total_issue
    if not finish_issue and previous is None:
        finish_issue = "previous_unavailable"
    yield dict(blank, kind="leg", leg=position + 1, from_control=previous_code,
               to_control="FINISH", elapsed_s=None if finish_issue else total - previous,
               reason=finish_issue or None, **finish_fields)


def records(data):
    root = ET.fromstring(data)
    if root.tag != "{" + NS[""] + "}ResultList" or root.get("iofVersion") != "3.0":
        raise InputError("需要带 IOF 3.0 标准命名空间及版本的 ResultList")
    status = root.get("status", "Complete")
    if status not in ("Complete", "Snapshot"):
        raise InputError(f"结果表状态 {status!r} 无法独立计算分母，请导出 Complete 或 Snapshot")
    if root.find(".//TeamResult", NS) is not None:
        raise InputError("此表含 TeamResult。请从计时系统单独导出个人赛组别")
    event = value(root, "Event/Name")
    if not event:
        raise InputError("缺少 Event/Name")
    digest = hashlib.sha256(data).hexdigest()
    multiple_races = len(root.findall("Event/Race", NS)) > 1
    classes = root.findall("ClassResult", NS)
    for c, class_result in enumerate(classes, 1):
        class_name = value(class_result, "Class/Name")
        if not class_name:
            raise InputError(f"C{c}: 缺少 Class/Name")
        class_status = value(class_result, "Class/Status") or "Normal"
        if class_status not in VOID | {"Normal", "Divided", "Joined"}:
            raise InputError(f"C{c}: 无法识别 Class/Status {class_status!r}")
        race_statuses = {}
        for node in class_result.findall("Class/RaceClass", NS):
            race = race_number(node)
            race_status = value(node, "Status") or None
            if race in race_statuses or race_status not in VOID | {
                None, "StartTimesNotAllocated", "StartTimesAllocated", "NotUsed", "Completed"
            }:
                raise InputError(f"C{c}: 第 {race} 赛次的 RaceClass 状态有误或重复")
            race_statuses[race] = race_status
        class_courses = {}
        for course in class_result.findall("Course", NS):
            race = race_number(course)
            if race in class_courses:
                raise InputError(f"C{c}: 第 {race} 赛次的组别路线不唯一")
            class_courses[race] = course
        for p, person in enumerate(class_result.findall("PersonResult", NS), 1):
            given, family = value(person, "Person/Name/Given"), value(person, "Person/Name/Family")
            runner = " ".join(filter(None, (given, family)))
            if re.fullmatch(r"[\u3400-\u9fff]+", family + given):
                runner = family + given
            results = person.findall("Result", NS)
            common = dict(event=event, list_status=status, class_name=class_name,
                          class_status=class_status, runner=runner or None, file_sha256=digest)
            if not results:
                row = dict.fromkeys(FIELDS)
                row.update(common, fork=(), kind="result", n=0, peer_n=0, reason="result_pending",
                           source_ref=f"C{c}/P{p}")
                yield None, row
                continue
            seen = set()
            for r, result in enumerate(results, 1):
                reference = f"C{c}/P{p}/R{r}"
                if (len(results) > 1 or multiple_races) and "raceNumber" not in result.attrib:
                    raise InputError(f"{reference}: 多赛次需要显式 raceNumber")
                race = race_number(result)
                if race in seen:
                    raise InputError(f"{reference}: 同一人赛次 {race} 重复")
                seen.add(race)
                result_status = value(result, "Status")
                if result_status not in RESULT_STATUSES:
                    raise InputError(f"{reference}: 无法识别 Result/Status {result_status!r}")
                course = result.find("Course", NS)
                if course is None:
                    course = class_courses.get(race)
                course_id, course_name = value(course, "Id"), value(course, "Name")
                items = punches(result, reference)
                fork = tuple(i.code for i in items if i.status != "Additional")
                course_key = ("id", course_id) if course_id else ("name", course_name)
                group = (c, race, course_key, fork)
                base = dict(common, race=race, race_status=race_statuses.get(race),
                            course_id=course_id or None, course=course_name or None, fork=fork,
                            bib=value(result, "BibNumber") or None, result_status=result_status)
                for row in leg_rows(base, result, reference, items):
                    yield group, row


def analyse(data):
    rows = []
    groups = defaultdict(list)
    with localcontext() as context:
        context.prec = 700
        for group, row in records(data):
            if row["kind"] == "leg":
                if row["class_status"] in VOID:
                    row["reason"] = row["reason"] or "class_invalidated"
                elif row["race_status"] in VOID | {"NotUsed"}:
                    row["reason"] = row["reason"] or "race_excluded"
                else:
                    groups[group, row["leg"]].append(row)
            rows.append(row)
        if not rows:
            raise InputError("结果表中没有可导出的个人成绩")
        for members in groups.values():
            times = sorted(row["elapsed_s"] for row in members
                           if row["elapsed_s"] is not None and row["result_status"] == "OK")
            n = len(times)
            median = (times[(n - 1) // 2] + times[n // 2]) / 2 if n else None
            ranks = {}
            for rank, duration in enumerate(times, 1):
                ranks.setdefault(duration, rank)
            for row in members:
                row.update(n=n, median_s=median)
                if row["reason"]:
                    continue
                if row["result_status"] != "OK":
                    row["reason"] = "result_unvalidated"
                elif n == 1:
                    row["reason"] = "no_peer"
                else:
                    duration = row["elapsed_s"]
                    rank = ranks[duration]
                    # Remove this result once. Equal durations are interchangeable.
                    excluded = rank - 1
                    peer_count = n - 1
                    left = (peer_count - 1) // 2
                    right = peer_count // 2
                    peer_median = (times[left + (left >= excluded)] + times[right + (right >= excluded)]) / 2
                    row.update(rank=rank, delta_s=duration - median, peer_n=peer_count,
                               peer_median_s=peer_median, peer_delta_s=duration - peer_median)
    return rows


def scalar(value):
    if isinstance(value, Decimal):
        text = format(value, "f")
        return (text.rstrip("0").rstrip(".") if "." in text else text) if value else "0"
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


REASONS = {
    "missing_punch": "漏打规定点", "time_absent": "未提供累计时间", "time_invalid": "秒数无效",
    "clock_reversed": "累计时间倒退", "after_finish": "打卡晚于终点", "previous_unavailable": "前点缺计时",
    "result_unvalidated": "整场成绩未获 OK", "no_peer": "缺少其他有效选手", "too_few_peers": "对手人数未达门槛",
    "additional_punch": "额外打卡", "no_course_splits": "无规定点明细", "result_pending": "尚无该选手成绩",
    "class_invalidated": "组别已作废", "race_excluded": "此组本赛次未举办或已作废",
    "finish_clocks_invalid": "起终时钟无法核实", "reported_total_differs": "时钟用时与公布成绩不同",
    "reported_total_invalid": "公布总成绩的秒数无效",
}


def write_coach(rows, out, min_peers, min_loss):
    groups = defaultdict(list)
    for row in rows:
        # A bib or name may be reused in another race or class.
        identity = "/".join(row["source_ref"].split("/")[:3])
        groups[identity].append(row)
    first = rows[0]
    out.write(f"{first['event']} · 教练复盘 · {first['list_status']}\n")
    out.write(f"筛选条件：本人以外至少 {min_peers} 人，用时高于对手中位数且慢至少 {scalar(min_loss)} 秒。\n")
    out.write(f"原始文件 SHA-256  {first['file_sha256']}\n")
    for identity, entries in groups.items():
        first = entries[0]
        out.write(f"\n{first['runner'] or '未载姓名'} · {first['bib'] or '无号码布'} · "
                  f"{first['class_name']} · 赛次 {first['race'] or '待定'} · "
                  f"{first['result_status'] or '待发成绩'} · {identity}\n")
        legs = [r for r in entries if r["kind"] == "leg"]
        supported = [r for r in legs if r["peer_n"] >= min_peers and r["peer_delta_s"] is not None]
        flags = sorted((r for r in supported if r["peer_delta_s"] > 0 and r["peer_delta_s"] >= min_loss),
                       key=lambda row: -row["peer_delta_s"])
        out.write(f"可比较 {len(supported)}/{len(legs)} 段，达到慢段阈值 {len(flags)} 段。\n")
        for row in flags:
            out.write(f"  第 {row['leg']} 段 {row['from_control']} → {row['to_control']}  "
                      f"用时 {scalar(row['elapsed_s'])} 秒，对手中位数 {scalar(row['peer_median_s'])} 秒"
                      f"（{row['peer_n']} 人），慢 {scalar(row['peer_delta_s'])} 秒；"
                      f"段名次 {row['rank']}/{row['n']}。{row['source_ref']}\n")
        reasons = defaultdict(list)
        for row in entries:
            reason = row["reason"]
            if row["kind"] == "leg" and not reason and row["peer_n"] < min_peers:
                reason = "too_few_peers"
            if reason:
                reasons[reason].append(row["source_ref"])
            if row["timing_note"]:
                reasons[row["timing_note"]].append(row["source_ref"])
        for reason, refs in reasons.items():
            out.write(f"  核对 {REASONS[reason]} · {reason}  {', '.join(refs)}\n")


def render(rows, fmt, out, min_peers=2, min_loss=Decimal(10)):
    if fmt == "coach":
        write_coach(rows, out, min_peers, min_loss)
        return
    if fmt == "json":
        out.write("[\n")
        for i, row in enumerate(rows):
            fields = ", ".join(f"{json.dumps(key)}: {scalar(row[key])}" for key in FIELDS)
            out.write(("," + "\n" if i else "") + "  {" + fields + "}")
        out.write("\n]\n")
    else:
        writer = csv.DictWriter(out, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: scalar(v) if isinstance(v, (tuple, Decimal)) else v
                             for k, v in row.items()})


def export(args):
    input_path = Path(args.input) if args.input != "-" else None
    output_path = Path(args.output) if args.output != "-" else None
    if input_path and output_path and input_path.resolve() == output_path.resolve():
        raise InputError("输入与输出指向同一文件")
    data = input_path.read_bytes() if input_path else sys.stdin.buffer.read()
    rows = analyse(data)
    if args.runner:
        rows = [r for r in rows if args.runner in
                (r["bib"], r["runner"], "/".join(r["source_ref"].split("/")[:2]))]
        if not rows:
            raise InputError(f"找不到选手 {args.runner!r}（可用号码布、完整姓名或 C1/P1）")
    fmt = args.format or ({".json": "json", ".txt": "coach"}.get(
        output_path.suffix.lower() if output_path else "", "csv"))
    min_loss, issue = seconds(args.min_loss)
    if issue or args.min_peers < 1:
        raise InputError("min-loss 应为非负有限秒数，min-peers 应为正整数")
    if output_path is None:
        buffer = io.StringIO()
        render(rows, fmt, buffer, args.min_peers, min_loss)
        sys.stdout.buffer.write(buffer.getvalue().encode("utf-8"))
        return
    path = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="",
                                         dir=output_path.parent, delete=False) as output:
            path = Path(output.name)
            render(rows, fmt, output, args.min_peers, min_loss)
        os.replace(path, output_path)
    finally:
        if path is not None:
            path.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="IOF 3.0 个人赛 ResultList XML，- 表示标准输入")
    parser.add_argument("-f", "--format", choices=("csv", "json", "coach"), help="默认 CSV，.json 或 .txt 自动识别")
    parser.add_argument("--runner", help="选择号码布、完整姓名或源位置 C1/P1；同名时各列一份")
    parser.add_argument("--min-peers", type=int, default=2, help="教练报告最少其他有效选手数，默认 2")
    parser.add_argument("--min-loss", default="10", help="教练报告最低慢于对手中位数的秒数，默认 10")
    parser.add_argument("-o", "--output", default="-", help="输出文件，默认写标准输出")
    args = parser.parse_args()
    try:
        export(args)
    except (InputError, ET.ParseError, OSError, LookupError) as exc:
        parser.exit(2, f"ForkLeg: {exc}\n")


if __name__ == "__main__":
    main()
