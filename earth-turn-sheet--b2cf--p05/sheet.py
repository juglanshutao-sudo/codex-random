"""Export one Earth orientation handoff row per exposure from frozen, local inputs."""
import argparse
import csv
import hashlib
import io
import os
import re
import sys
import tempfile
from bisect import bisect_right
from collections import Counter
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

MJD_EPOCH = date(1858, 11, 17)
NTP_MJD = 15020
POLICIES = {"final": {"B"}, "observed": {"B", "I"}, "all": {"B", "I", "P"}}
FIELDS = (
    "id mjd_utc input_row status ut1_utc_s pm_x_arcsec pm_y_arcsec ut1_reason pm_reason "
    "left_mjd right_mjd left_line right_line ut1_left_grade ut1_right_grade "
    "pm_left_grade pm_right_grade left_tai_utc_s right_tai_utc_s policy "
    "eop_sha256 leap_sha256 exposures_sha256"
).split()


@dataclass(frozen=True)
class Sample:
    grade: str
    values: tuple


@dataclass(frozen=True)
class Daily:
    line: int
    ut1: Sample
    pm: Sample


def pick(b_values, a_values, flag):
    if all(number is not None for number in b_values):
        return Sample("B", b_values)
    if flag in {"I", "P"} and all(number is not None for number in a_values):
        return Sample(flag, a_values)
    return Sample("", ())


def parse_eop(blob):
    days = {}
    for line_no, line in enumerate(blob.decode("ascii").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            if not re.fullmatch(r" *\d{1,5}\.00", line[7:15]):
                raise ValueError("需要 0h UTC 的 MJD 定长记录")
            day = int(Decimal(line[7:15]))
            calendar = MJD_EPOCH + timedelta(days=day)
            if tuple(map(int, (line[:2], line[2:4], line[4:6]))) != (
                calendar.year % 100, calendar.month, calendar.day
            ):
                raise ValueError("日期与 MJD 不一致")
            if day in days:
                raise ValueError(f"重复的 MJD {day}")
            if days and day <= previous:
                raise ValueError("MJD 顺序错误")

            def number(start, end):
                field = line[start:end].strip()
                if not field:
                    return None
                if not re.fullmatch(r"[+-]?\d*\.\d+", field):
                    raise ValueError(f"第 {start + 1}–{end} 栏数值无效")
                if len(line) < end:
                    raise ValueError(f"第 {start + 1}–{end} 栏被截断")
                return Decimal(field)
            ut1 = pick((number(154, 165),), (number(58, 68),), line[57:58])
            pm = pick((number(134, 144), number(144, 154)),
                      (number(18, 27), number(37, 46)), line[16:17])
            days[day] = Daily(line_no, ut1, pm)
            previous = day
        except ValueError as error:
            raise ValueError(f"地球定向表第 {line_no} 行：{error}") from error
    if not days:
        raise ValueError("地球定向表为空")
    return days


@dataclass(frozen=True)
class LeapTable:
    days: list
    offsets: list
    expiry: int

    def offset(self, day):
        idx = bisect_right(self.days, day) - 1
        if idx >= 0 and day < self.expiry:
            return self.offsets[idx]
        return None


def parse_leaps(blob):
    days, offsets = [], []
    expiry = None
    for line_no, line in enumerate(blob.decode("ascii").splitlines(), start=1):
        try:
            if line.startswith("#@"):
                if expiry is not None:
                    raise ValueError("重复失效日期")
                seconds = int(line[2:].strip())
                if seconds % 86400:
                    raise ValueError("失效标记须为 UTC 零时")
                expiry = NTP_MJD + seconds // 86400
                continue
            record = line.partition("#")[0].split()
            if not record:
                continue
            seconds, offset = map(int, record)
            if seconds % 86400:
                raise ValueError("生效时刻须为 UTC 零时")
            day = NTP_MJD + seconds // 86400
            if days and (day <= days[-1] or abs(offset - offsets[-1]) != 1):
                raise ValueError("生效日或相邻闰秒差错误")
            days.append(day)
            offsets.append(offset)
        except ValueError as error:
            raise ValueError(f"闰秒表第 {line_no} 行：{error}") from error
    if not days or expiry is None or expiry <= days[-1]:
        raise ValueError("闰秒表需要有效记录和位于记录之后的 #@ 失效日")
    return LeapTable(days, offsets, expiry)


def epoch(window, leaps, policy, mjd):
    left = int(mjd)
    fraction = mjd - left
    right = left + int(bool(fraction))
    result = {"left_mjd": left, "right_mjd": right}
    rows = [window.get(left), window.get(right)]
    for label, day, row in zip(("left", "right"), (left, right), rows):
        result[f"{label}_line"] = row.line if row else ""
        result[f"{label}_tai_utc_s"] = leaps.offset(day)
        for kind in ("ut1", "pm"):
            result[f"{kind}_{label}_grade"] = getattr(row, kind).grade if row else ""
    start, end = next(iter(window)), next(reversed(window))
    for kind, fields in (("ut1", ("ut1_utc_s",)), ("pm", ("pm_x_arcsec", "pm_y_arcsec"))):
        if left < start or right > end:
            reason = "outside_eop"
        elif None in rows:
            reason = "missing_day"
        else:
            a, b = (getattr(row, kind) for row in rows)
            if not a.values or not b.values:
                reason = "missing_value"
            elif a.grade not in POLICIES[policy] or b.grade not in POLICIES[policy]:
                reason = "grade_excluded"
            elif fraction and kind == "ut1" and None in (leaps.offset(left), leaps.offset(right)):
                reason = "leap_coverage"
            else:
                reason = ""
                for field, x, y in zip(fields, a.values, b.values):
                    delta = y - x
                    if fraction and kind == "ut1":
                        delta -= leaps.offset(right) - leaps.offset(left)
                    result[field] = format(x + delta * fraction, "f")
        result[kind + "_reason"] = reason
    count = sum(result[key] == "" for key in ("ut1_reason", "pm_reason"))
    result["status"] = ("unavailable", "partial", "ok")[count]
    return result


def handoff(eop, leap, exposures, policy, stream):
    window = parse_eop(eop)
    leaps = parse_leaps(leap)
    reader = csv.DictReader(io.StringIO(exposures.decode("utf-8-sig"), newline=""), strict=True)
    if not reader.fieldnames or set(reader.fieldnames) != {"id", "mjd_utc"} or len(reader.fieldnames) != 2:
        raise ValueError("曝光 CSV 需要 id,mjd_utc 两列")
    writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    counts = Counter()
    hashes = {name + "_sha256": hashlib.sha256(blob).hexdigest()
              for name, blob in (("eop", eop), ("leap", leap), ("exposures", exposures))}
    for entry in reader:
        if None in entry or None in entry.values():
            raise ValueError(f"曝光 CSV 第 {reader.line_num} 行列数不符")
        if not entry["id"].strip():
            raise ValueError(f"曝光 CSV 第 {reader.line_num} 行缺少 id")
        raw = entry["mjd_utc"].strip()
        if not re.fullmatch(r"\d{1,5}(?:\.\d{1,18})?", raw):
            detail = dict(status="unavailable", ut1_reason="invalid_mjd", pm_reason="invalid_mjd")
        else:
            detail = epoch(window, leaps, policy, Decimal(raw))
        writer.writerow({**entry, **detail, **hashes, "policy": policy, "input_row": reader.line_num})
        counts[detail["status"]] += 1
    return counts


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("eop", type=Path, help="USNO finals2000A 定长表")
    parser.add_argument("leaps", type=Path, help="IERS / IANA NTP leap-seconds.list")
    parser.add_argument("exposures", type=Path, help="UTF-8 CSV，表头 id,mjd_utc")
    parser.add_argument("--policy", choices=POLICIES, default="observed",
                        help="final 仅 B，observed 允许 B/I（默认），all 允许 B/I/P")
    parser.add_argument("-o", "--output", type=Path, help="输出 CSV，省略则写至标准输出")
    args = parser.parse_args(argv)
    try:
        paths = (args.eop, args.leaps, args.exposures)
        blobs = [p.read_bytes() for p in paths]
        if args.output is None:
            counts = handoff(*blobs, args.policy, sys.stdout)
        else:
            if args.output.exists() and any(args.output.samefile(p) for p in paths):
                raise ValueError("输出路径指向输入文件")
            with tempfile.NamedTemporaryFile("w", encoding="utf-8", newline="", delete=False,
                                             dir=args.output.parent) as staged:
                try:
                    counts = handoff(*blobs, args.policy, staged)
                    staged.close()
                    os.replace(staged.name, args.output)
                finally:
                    Path(staged.name).unlink(missing_ok=True)
        print(f"曝光 {sum(counts.values())} ｜ 完整 {counts['ok']} ｜ 部分 {counts['partial']} ｜ 无解 {counts['unavailable']}",
              file=sys.stderr)
        return 0
    except (OSError, ValueError, csv.Error) as error:
        print(f"earth-turn-sheet: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
