"""Coverage-aware parsing and per-station gap discovery for NOAA GHCN-Daily."""
import calendar
import csv
import hashlib
import io
import re
from collections import Counter
from dataclasses import dataclass
from datetime import date
from pathlib import Path

STATION = re.compile(r"[A-Z0-9]{11}")
ELEMENT = re.compile(r"[A-Z0-9]{4}")
VALUE = re.compile(rb" *-?[0-9]+")
REASONS = ("sentinel", "quality_flag", "missing_row")


def ordinal(value):
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError(f"日期须为 YYYY-MM-DD，收到 {value!r}")
    return date.fromisoformat(value).toordinal()


def iso(day):
    return date.fromordinal(day).isoformat()


def span(start, end):
    return {"start": iso(start), "end": iso(end), "days": end - start + 1}


def identifier(value, pattern, name):
    if not pattern.fullmatch(value):
        raise ValueError(f"非法{name} {value!r}")
    return value


@dataclass(frozen=True)
class Record:
    slots: bytes
    source: str
    line: int


def load_records(paths, elements, selected, window):
    """Keep only records intersecting the request. Preserve exact input fingerprints."""
    records, stations, sources = {}, set(), []
    first_month = iso(window[0])[:7].replace("-", "")
    last_month = iso(window[1])[:7].replace("-", "")
    for number, path in enumerate(paths, 1):
        digest = hashlib.sha256()
        source = f"D{number}"
        rows = 0
        with Path(path).open("rb") as handle:
            for rows, raw in enumerate(handle, 1):
                digest.update(raw)
                line = raw.removesuffix(b"\n").removesuffix(b"\r")
                where = f"{path} 第 {rows} 行"
                if len(line) != 269 or any(c < 32 or c > 126 for c in line):
                    raise ValueError(f"{where} 须有 269 个可打印 ASCII 字节")
                station = identifier(line[:11].decode(), STATION, f"站号（{where}）")
                ym = line[11:17].decode()
                if not re.fullmatch(r"[0-9]{6}", ym) or not int(ym[:4]) or not 1 <= int(ym[4:]) <= 12:
                    raise ValueError(f"{where} 年月无效")
                element = identifier(line[17:21].decode(), ELEMENT, f"要素（{where}）")
                stations.add(station)
                if element not in elements or selected and station not in selected or not first_month <= ym <= last_month:
                    continue
                year, month = int(ym[:4]), int(ym[4:])
                key = (station, element, year, month)
                if key in records:
                    raise ValueError(f"{where} 重复站点、年月和要素 {key}")
                slots = line[21:]
                for i in range(calendar.monthrange(year, month)[1]):
                    if not VALUE.fullmatch(slots[i*8:i*8+5]):
                        raise ValueError(f"{where} 第 {i+1} 日数值槽无效")
                records[key] = Record(slots, source, rows)
        sources.append({"id": source, "name": Path(path).name, "sha256": digest.hexdigest(), "rows": rows})
    return records, stations, sources


def load_coverage(path):
    intervals = {}
    if not path:
        return intervals, None
    raw = Path(path).read_bytes()
    provenance = {"name": Path(path).name, "sha256": hashlib.sha256(raw).hexdigest()}
    with io.StringIO(raw.decode("utf-8-sig"), newline="") as handle:
        reader = csv.DictReader(handle)
        if sorted(reader.fieldnames or []) != ["element", "end", "start", "station"]:
            raise ValueError("覆盖表需要且只接受 station,element,start,end 四列")
        for row in reader:
            try:
                if None in row or None in row.values():
                    raise ValueError("列数不符")
                station = identifier(row["station"], STATION, "站号")
                element = identifier(row["element"], ELEMENT, "要素")
                a, b = ordinal(row["start"]), ordinal(row["end"])
                if a > b:
                    raise ValueError("覆盖开始日晚于结束日")
            except ValueError as error:
                raise ValueError(f"{path} 第 {reader.line_num} 行 {error}") from error
            intervals.setdefault((station, element), []).append((a,b))
    return intervals, provenance


def clipped(intervals, window):
    """Union adjacent intervals; preserve internal periods without coverage evidence."""
    result = []
    for left, right in sorted(intervals):
        a, b = max(window[0], left), min(window[1], right)
        if a > b:
            continue
        if result and a <= result[-1][1] + 1:
            result[-1] = (result[-1][0], max(b, result[-1][1]))
        else:
            result.append((a,b))
    return result


def complement(intervals, window):
    cursor = window[0]
    for a,b in intervals:
        if cursor < a:
            yield cursor,a-1
        cursor = b+1
    if cursor <= window[1]:
        yield cursor,window[1]


def classify(record, day, quality):
    """Return reason and QFLAG. Zero and trace still count as available."""
    if record is None:
        return "missing_row", "", False
    offset = (day-1)*8
    value = int(record.slots[offset:offset+5])
    flag = chr(record.slots[offset+6]).strip()
    if value == -9999:
        return "sentinel", flag, False
    if flag and quality == "reject":
        return "quality_flag", flag, False
    return "valid", flag, value == 0


def analyze_station(station, element, intervals, window, records, quality):
    counts = Counter()
    gaps, evidence = [], []
    for a,b in intervals:
        gap = None
        piece = None
        for current in range(a,b+1):
            d = date.fromordinal(current)
            record = records.get((station,element,d.year,d.month))
            reason,flag,zero = classify(record, d.day, quality)
            counts[reason] += 1
            counts["valid_zero"] += zero
            counts["flagged_value"] += bool(flag) and reason != "sentinel"
            if reason == "valid":
                gap = piece = None
                continue
            if gap is None:
                gap = {"station":station, "element":element, "a":current, "b":current,
                       "id":f"{station}.{element}.{d.isoformat()}", "left_censored":current == a,
                       "right_censored":False, "reasons":Counter()}
                gaps.append(gap)
            gap["b"], gap["right_censored"] = current, current == b
            gap["reasons"][reason] += 1
            row_month = f"{d.year:04}-{d.month:02}"
            detail = {"gap_id":gap["id"], "station":station, "element":element,
                      "reason":reason, "qflag":flag, "row_month":row_month,
                      "source":record.source if record else None, "line":record.line if record else None}
            if piece is None or piece["detail"] != detail:
                piece = {"a":current, "b":current, "detail":detail}
                evidence.append(piece)
            piece["b"] = current
    known = sum(b-a+1 for a,b in intervals)
    summary = {"station":station, "element":element, "covered_days":known,
               "unknown_days":window[1]-window[0]+1-known, "valid_days":counts["valid"],
               "valid_zero_days":counts["valid_zero"], "flagged_value_days":counts["flagged_value"],
               "gap_days":known-counts["valid"], **{name+"_days":counts[name] for name in REASONS}}
    return gaps,evidence,summary
