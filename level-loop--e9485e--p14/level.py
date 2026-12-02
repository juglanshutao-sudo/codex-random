#!/usr/bin/env python3
"""Reduce and check a single differential levelling traverse in millimetres."""
import argparse
import csv
from copy import deepcopy
from decimal import Decimal, localcontext
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import sys

COLUMNS = ("setup", "from", "to", "backsight_m", "foresight_m", "distance_m")


class BookError(ValueError):
    pass


def label(value, field):
    if not isinstance(value, str) or not value.strip() or not value.isprintable():
        raise BookError(f"{field} 应为单行非空文本")
    return value.strip()


def scaled(value, field):
    """Return thousandths of the supplied unit; no floating point or silent rounding."""
    if not isinstance(value, str) or not re.fullmatch(r"-?[0-9]+(?:\.[0-9]{1,3})?", value):
        raise BookError(f"{field} 需要十进制文本，最多三位小数，如 1.230")
    whole, _, frac = value.lstrip("-").partition(".")
    number = int(whole) * 1000 + int(frac.ljust(3, "0"))
    return -number if value.startswith("-") else number


def keys(obj, required, where):
    if not isinstance(obj, dict) or set(obj) != set(required):
        raise BookError(f"{where} 字段应为 {', '.join(required)}")


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise BookError(f"控制文件字段重复 {key}")
        result[key] = value
    return result


def read_benchmark(point, where):
    keys(point, ("point", "height_m", "reference"), where)
    point["point"] = label(point["point"], f"{where}.point")
    point["reference"] = label(point["reference"], f"{where}.reference")
    point["height_mm"] = scaled(point["height_m"], f"{where}.height_m")


def controls(raw):
    doc = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_object)
    required = ("route","type","datum","start","end","rule")
    with_checks = isinstance(doc, dict) and "checks" in doc
    keys(doc, required + (("checks",) if with_checks else ()), "路线控制")
    for key in ("route","datum"):
        doc[key] = label(doc[key], key)
    if doc["type"] not in ("loop","link"):
        raise BookError("type 应为 loop 或 link")
    for end in ("start","end"):
        read_benchmark(doc[end], end)
    if with_checks:
        if not isinstance(doc["checks"], list):
            raise BookError("checks 应为按路线顺序排列的中间基点数组")
        points = {doc["start"]["point"], doc["end"]["point"]}
        for i, point in enumerate(doc["checks"], 1):
            read_benchmark(point, f"checks[{i}]")
            if point["point"] in points:
                raise BookError(f"中间基点与其他控制点重复 {point['point']}")
            points.add(point["point"])
    same = doc["start"]["point"] == doc["end"]["point"]
    if (doc["type"] == "loop") != same:
        raise BookError("闭合路线的首末点必须相同，附合路线的首末点必须不同")
    if same and doc["start"]["height_mm"] != doc["end"]["height_mm"]:
        raise BookError("闭合路线首末点的基准高程不同")
    rule = doc["rule"]
    keys(rule, ("label","mm_per_sqrt_km"), "rule")
    rule["label"] = label(rule["label"], "rule.label")
    if scaled(rule["mm_per_sqrt_km"], "rule.mm_per_sqrt_km") <= 0:
        raise BookError("限差系数必须大于零")
    return doc


def stations(raw, control):
    reader = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    names = next(reader, [])
    if len(names) != len(COLUMNS) or set(names) != set(COLUMNS):
        raise BookError("手簿表头应含且仅含 " + ", ".join(COLUMNS))
    rows = []
    current = control["start"]["point"]
    final = control["end"]["point"]
    setups, points = set(), {current}
    reached = False
    try:
        for cells in reader:
            if not cells:
                continue
            where = f"手簿第 {reader.line_num} 行"
            if len(cells) != len(names):
                raise BookError(f"{where} 列数与表头不符")
            fields = dict(zip(names, cells))
            row = {}
            for key in ("setup","from","to"):
                row[key] = label(fields[key], f"{where} {key}")
            if reached:
                raise BookError(f"{where} 在终点之后仍有观测，请检查路线或分开处理")
            if row["setup"] in setups:
                raise BookError(f"{where} 测站编号重复 {row['setup']}")
            if row["from"] != current:
                raise BookError(f"{where} 路线断开，预期起点 {current}，读到 {row['from']}")
            if row["to"] == current or (row["to"] in points and row["to"] != final):
                raise BookError(f"{where} 重复经过点 {row['to']}，请检查路线或按独立路线拆分")
            for key in ("backsight","foresight","distance"):
                number = scaled(fields[key+"_m"].strip(), f"{where} {key}_m")
                if number < 0 or (key == "distance" and number == 0):
                    raise BookError(f"{where} 尺读数须非负，路线分段距离须大于零")
                row[key+"_mm"] = number
            row["line"] = reader.line_num
            row["raw_delta_mm"] = row["backsight_mm"] - row["foresight_mm"]
            rows.append(row)
            current = row["to"]
            reached = current == final
            setups.add(row["setup"])
            points.add(current)
    except csv.Error as error:
        raise BookError(f"手簿第 {reader.line_num} 行 CSV 结构错误 {error}") from error
    if not rows:
        raise BookError("手簿缺少测站")
    if not reached:
        raise BookError(f"手簿终点 {current} 与控制终点 {final} 不符")
    return rows


def nearest(numerator, denominator):
    """Round the signed rational to the nearest integer, exact halves away from zero."""
    v = (2 * abs(numerator) + denominator) // (2 * denominator)
    return -v if numerator < 0 else v


def tolerance(error, distance, coefficient):
    # c = coefficient / 1000. L_km = distance_mm / 1_000_000.
    fits = error**2 * 10**12 <= coefficient**2 * distance
    with localcontext() as context:
        context.prec = 40
        limit = Decimal(coefficient) * Decimal(distance).sqrt() / 10**6
    return fits, f"{limit:.3f}"


def reduce_route(control, rows):
    """Derive each report from a snapshot; use successive controls as fixed marks."""
    control = deepcopy(control)
    derived = {"chainage_mm", "raw_height_mm", "correction_mm", "cumulative_correction_mm",
               "adjusted_delta_mm", "adjusted_height_mm"}
    rows = [{key: value for key, value in row.items() if key not in derived} for row in rows]
    start = control["start"]["height_mm"]
    known_end = control["end"]["height_mm"]
    bs = sum(r["backsight_mm"] for r in rows)
    fs = sum(r["foresight_mm"] for r in rows)
    distance = sum(r["distance_mm"] for r in rows)
    error = start + bs - fs - known_end
    coefficient = scaled(control["rule"]["mm_per_sqrt_km"], "rule")
    route_fits, route_limit = tolerance(error, distance, coefficient)
    chain, raw_height = 0, start
    for row in rows:
        chain += row["distance_mm"]
        raw_height += row["raw_delta_mm"]
        row.update(chainage_mm=chain, raw_height_mm=raw_height)

    checks = control.get("checks", [])
    # Boundaries are exclusive indexes into rows. A section ends on a known mark.
    boundaries = [0]
    if checks:
        arrivals = {row["to"]: i for i, row in enumerate(rows, 1)}
        for mark in checks:
            index = arrivals.get(mark["point"], 0)
            if index <= boundaries[-1]:
                raise BookError(f"手簿中缺少中间基点或顺序不符 {mark['point']}")
            boundaries.append(index)
    boundaries.append(len(rows))
    marks = [control["start"], *checks, control["end"]]
    segments = []
    for i, (begin, end) in enumerate(zip(boundaries, boundaries[1:])):
        origin, target = marks[i:i+2]
        previous_chain = rows[begin-1]["chainage_mm"] if begin else 0
        previous_height = rows[begin-1]["raw_height_mm"] if begin else start
        segment_distance = rows[end-1]["chainage_mm"] - previous_chain
        observed = rows[end-1]["raw_height_mm"] - previous_height
        known = target["height_mm"] - origin["height_mm"]
        fits, limit = tolerance(observed-known, segment_distance, coefficient)
        segments.append({"from":origin["point"], "to":target["point"],
                         "first_line":rows[begin].get("line"), "last_line":rows[end-1].get("line"),
                         "distance_mm":segment_distance, "observed_delta_mm":observed,
                         "known_delta_mm":known, "misclosure_mm":observed-known,
                         "limit_mm_display":limit, "within_limit":fits})
    fits = route_fits and all(seg["within_limit"] for seg in segments)
    accumulated = 0
    if fits:
        for seg, begin, end in zip(segments, boundaries, boundaries[1:]):
            chain_in_segment = previous = 0
            for row in rows[begin:end]:
                chain_in_segment += row["distance_mm"]
                correction = nearest(-seg["misclosure_mm"]*chain_in_segment, seg["distance_mm"])
                step = correction - previous
                accumulated += step
                row.update(correction_mm=step, cumulative_correction_mm=accumulated,
                           adjusted_delta_mm=row["raw_delta_mm"]+step,
                           adjusted_height_mm=row["raw_height_mm"]+accumulated)
                previous = correction
    report = {
        "status": "within_limit" if fits else "over_limit",
        "control": control,
        "summary": {"setups":len(rows), "distance_mm":distance, "sum_backsight_mm":bs,
                    "sum_foresight_mm":fs, "observed_delta_mm":bs-fs,
                    "known_delta_mm":known_end-start, "observed_end_height_mm":raw_height,
                    "misclosure_mm":error, "limit_mm_display":route_limit,
                    "correction_sum_mm":accumulated if fits else None,
                    "adjusted_end_height_mm":raw_height+accumulated if fits else None},
        "stations":rows
    }
    if checks:
        report["segments"] = segments
        report["summary"]["whole_route_within_limit"] = route_fits
    return report


def metres(mm):
    return f"{'-' if mm < 0 else ''}{abs(mm)//1000}.{abs(mm)%1000:03d}"


def ledger(report):
    c, s = report["control"], report["summary"]
    ok = report["status"] == "within_limit"
    kind = "闭合" if c["type"] == "loop" else "附合"
    lines = [f"{c['route']} | {kind}水准路线 | {c['datum']}"]
    for key, title in [("start","起算"), ("end","检核")]:
        control = c[key]
        lines.append(f"{title} {control['point']}  {metres(control['height_mm'])} m  {control['reference']}")
    lines += [
        f"路线 {metres(s['distance_mm'])} m / {s['setups']} 站。Σ后视 {metres(s['sum_backsight_mm'])} m，Σ前视 {metres(s['sum_foresight_mm'])} m",
        f"实测高差 {metres(s['observed_delta_mm'])} m，已知高差 {metres(s['known_delta_mm'])} m，实测终点 {metres(s['observed_end_height_mm'])} m",
        f"闭合差 {s['misclosure_mm']:+d} mm，限差 ±{s['limit_mm_display']} mm（{c['rule']['mm_per_sqrt_km']} mm/√km，{c['rule']['label']}）",
    ]
    if report.get("segments"):
        for mark in c["checks"]:
            lines.append(f"中间控制 {mark['point']}  {metres(mark['height_mm'])} m  {mark['reference']}")
        overall = "限内" if s["whole_route_within_limit"] else "超限"
        lines.append(f"全线检核 {overall}。按相邻控制点分别检核各段。")
        for seg in report["segments"]:
            state = "限内" if seg["within_limit"] else "超限"
            lines.append(f"  {seg['from']} → {seg['to']}（CSV {seg['first_line']}–{seg['last_line']} 行）"
                         f" {metres(seg['distance_mm'])} m，闭合差 {seg['misclosure_mm']:+d} mm，"
                         f"限差 ±{seg['limit_mm_display']} mm，{state}")
    decision = "限内，按沿程距离分配改正。" if ok else "超限，保留原始成果。请核对基点、读数和转点衔接，必要时复测。"
    header = "CSV行\t测站\t由\t至\t后视m\t前视m\t段长m\t累计m\t高差m\t实测高程m"
    if ok:
        header += "\t改正mm\t累计改正mm\t改后高差m\t改后高程m"
    lines.extend([decision, "", header])
    for row in report["stations"]:
        cells = [str(row["line"]), row["setup"], row["from"], row["to"]]
        cells += [metres(row[k]) for k in ("backsight_mm","foresight_mm","distance_mm","chainage_mm",
                                            "raw_delta_mm","raw_height_mm")]
        if ok:
            cells.extend([str(row["correction_mm"]),str(row["cumulative_correction_mm"]),
                          metres(row["adjusted_delta_mm"]),metres(row["adjusted_height_mm"])])
        lines.append("\t".join(cells))
    if ok:
        lines.append(f"改正合计 {s['correction_sum_mm']:+d} mm，改后终点 {metres(s['adjusted_end_height_mm'])} m。")
    for name, record in report["sources"].items():
        lines.append(f"{name}  {record['file']}  SHA-256 {record['sha256']}")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="复核一条闭合或附合水准路线，限内输出逐站平差")
    parser.add_argument("control", type=Path, help="控制点和限差规则 JSON")
    parser.add_argument("book", type=Path, help="原始测站 CSV")
    parser.add_argument("--format", choices=("text","json"), default="text")
    args = parser.parse_args()
    try:
        raw_control = args.control.read_bytes()
        raw_book = args.book.read_bytes()
        control = controls(raw_control)
        report = reduce_route(control, stations(raw_book, control))
        report["sources"] = {
            "control":{"file":args.control.name,"sha256":sha256(raw_control).hexdigest()},
            "book":{"file":args.book.name,"sha256":sha256(raw_book).hexdigest()}}
    except (ValueError, OSError, csv.Error) as error:
        parser.exit(2, f"level-loop: {error}\n")
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json" else ledger(report))
    return 0 if report["status"] == "within_limit" else 1


if __name__ == "__main__":
    sys.exit(main())
