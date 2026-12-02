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
from decimal import Decimal, InvalidOperation, localcontext
from pathlib import Path
from xml.etree import ElementTree as ET

NS = {"": "http://www.orienteering.org/datastandard/3.0"}
RESULT_STATUSES = set("""OK Finished MissingPunch Disqualified DidNotFinish Active Inactive
    OverTime SportingWithdrawal NotCompeting Moved MovedUp DidNotStart DidNotEnter Cancelled""".split())
FIELDS = """event list_status class_name race course_id course fork runner bib result_status
    kind leg from_control to_control elapsed_s rank n median_s delta_s reason
    punch_status source_time source_ref file_sha256""".split()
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


def leg_rows(base, result, reference, items):
    blank = dict.fromkeys(FIELDS)
    blank.update(base, n=0)
    total_raw = value(result, "Time")
    total, total_issue = seconds(total_raw)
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
        yield dict(blank, kind="result", reason="no_course_splits", source_time=total_raw or None,
                   source_ref=f"{reference}/Time")
        return

    finish_issue = total_issue
    if not finish_issue and previous is None:
        finish_issue = "previous_unavailable"
    yield dict(blank, kind="leg", leg=position + 1, from_control=previous_code,
               to_control="FINISH", elapsed_s=None if finish_issue else total - previous,
               reason=finish_issue or None, source_time=total_raw or None, source_ref=f"{reference}/Time")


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
        class_courses = {}
        for course in class_result.findall("Course", NS):
            race = race_number(course)
            if race in class_courses:
                raise InputError(f"C{c}: 第 {race} 赛次的组别路线不唯一")
            class_courses[race] = course
        for p, person in enumerate(class_result.findall("PersonResult", NS), 1):
            runner = " ".join(filter(None, (value(person, "Person/Name/Given"),
                                           value(person, "Person/Name/Family"))))
            results = person.findall("Result", NS)
            if not results:
                raise InputError(f"C{c}/P{p}: 缺少 Result")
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
                base = dict(event=event, list_status=status, class_name=class_name, race=race,
                            course_id=course_id or None, course=course_name or None, fork=fork,
                            runner=runner or None, bib=value(result, "BibNumber") or None,
                            result_status=result_status, file_sha256=digest)
                for row in leg_rows(base, result, reference, items):
                    yield group, row


def analyse(data):
    rows = []
    groups = defaultdict(list)
    with localcontext() as context:
        context.prec = 700
        for group, row in records(data):
            if row["kind"] == "leg":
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
                    row.update(rank=ranks[duration], delta_s=duration - median)
    return rows


def scalar(value):
    if isinstance(value, Decimal):
        text = format(value, "f")
        return (text.rstrip("0").rstrip(".") if "." in text else text) if value else "0"
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def render(rows, fmt, out):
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
    fmt = args.format or ("json" if output_path and output_path.suffix.lower() == ".json" else "csv")
    if output_path is None:
        buffer = io.StringIO()
        render(rows, fmt, buffer)
        sys.stdout.buffer.write(buffer.getvalue().encode("utf-8"))
        return
    path = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="",
                                         dir=output_path.parent, delete=False) as output:
            path = Path(output.name)
            render(rows, fmt, output)
        os.replace(path, output_path)
    finally:
        if path is not None:
            path.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="IOF 3.0 个人赛 ResultList XML，- 表示标准输入")
    parser.add_argument("-f", "--format", choices=("csv", "json"), help="默认 CSV，.json 输出自动识别")
    parser.add_argument("-o", "--output", default="-", help="输出文件，默认写标准输出")
    args = parser.parse_args()
    try:
        export(args)
    except (InputError, ET.ParseError, OSError, LookupError) as exc:
        parser.exit(2, f"ForkLeg: {exc}\n")


if __name__ == "__main__":
    main()
