#!/usr/bin/env python3
"""Build and verify a two-dimensional Bowditch traverse workbook."""
import argparse
import csv
import json
import re
import sys
import tempfile
from dataclasses import dataclass
from decimal import Decimal, DecimalException, localcontext
from math import cos, radians, sin
from pathlib import Path


OBS = ("from", "to", "azimuth", "distance")
FIELDS = OBS + (
    "unit", "azimuth_deg", "weight", "raw_dE", "raw_dN", "correction_E",
    "correction_N", "adjusted_dE", "adjusted_dN", "raw_E", "raw_N",
    "adjusted_E", "adjusted_N",
)
Z = Decimal(0)
ONE = Decimal(1)
NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?\Z")
DMS = re.compile(r"([0-9]{1,3}):([0-9]{1,2}):([0-9]{1,2}(?:\.[0-9]+)?)\Z")


class BookError(ValueError):
    """Invalid fieldbook or report."""


def num(value, label):
    token = str(value)
    if not NUMBER.fullmatch(token):
        raise BookError(f"{label} 需要有限十进制数，收到 {value!r}")
    return Decimal(token)


def fmt(value):
    """Report 17 significant digits. No display value is reused for computation."""
    if value.is_zero():
        return "0"
    rounded = Decimal(format(value, ".17g")).normalize()
    return format(rounded, "f") if -6 <= rounded.adjusted() <= 16 else str(rounded)


def station(value, label):
    if not isinstance(value, str) or not value.strip() or not value.isprintable():
        raise BookError(f"{label} 需要非空、可打印的站名")
    return value.strip()


def bearing(token, label):
    if ":" in token:
        match = DMS.fullmatch(token)
        if not match:
            raise BookError(f"{label} 度分秒格式应为 D:MM:SS.s")
        degree, minute, second = map(Decimal, match.groups())
        if minute >= 60 or second >= 60:
            raise BookError(f"{label} 的分和秒必须小于 60")
        angle = degree + minute / 60 + second / 3600
    else:
        angle = num(token, label)
    if not Z <= angle < 360:
        raise BookError(f"{label} 必须在 [0°, 360°) 内")
    return angle


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise BookError(f"重复 JSON 字段 {key}")
        result[key] = value
    return result


def load_json(path, *, control=False):
    with path.open(encoding="utf-8-sig") as source:
        numbers = {"parse_int": str, "parse_float": str} if control else {}
        return json.load(source, object_pairs_hook=unique_keys, **numbers)


def keys(data, expected, label):
    if not isinstance(data, dict) or set(data) != set(expected):
        raise BookError(f"{label} 字段必须为 {', '.join(sorted(expected))}")


@dataclass(frozen=True)
class ControlPoint:
    name: str
    east: Decimal
    north: Decimal

    @classmethod
    def read(cls, data, label):
        keys(data, ("station", "east", "north"), label)
        return cls(station(data["station"], label), num(data["east"], label + ".east"),
                   num(data["north"], label + ".north"))


@dataclass(frozen=True)
class Setup:
    mode: str
    unit: str
    start: ControlPoint
    end: ControlPoint
    minimum: Decimal

    @classmethod
    def read(cls, data):
        if not isinstance(data, dict) or data.get("mode") not in ("loop", "link"):
            raise BookError("mode 应为 loop（闭合导线）或 link（已知两端的附合导线）")
        mode = data["mode"]
        required = ["mode", "unit", "start", "min_ratio"]
        if mode == "link":
            required.append("end")
        keys(data, required, "控制文件")
        if data["unit"] not in ("m", "ft"):
            raise BookError("unit 应为 m 或 ft，坐标与距离使用同一单位")
        start = ControlPoint.read(data["start"], "start")
        end = start if mode == "loop" else ControlPoint.read(data["end"], "end")
        if mode == "link" and end.name == start.name:
            raise BookError("附合导线的起、终控制点站号必须不同")
        minimum = num(data["min_ratio"], "min_ratio")
        if minimum <= 0:
            raise BookError("min_ratio 必须大于 0")
        return cls(mode, data["unit"], start, end, minimum)


@dataclass(frozen=True)
class Leg:
    source: str
    target: str
    bearing_text: str
    distance_text: str
    azimuth: Decimal
    distance: Decimal


def read_rows(path, fields):
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source, strict=True)
        if reader.fieldnames != list(fields):
            raise BookError(f"{path.name} 表头应为 {','.join(fields)}")
        rows = []
        for row in reader:
            if None in row or None in row.values():
                raise BookError(f"{path.name} 第 {reader.line_num} 行字段数错误")
            rows.append(row)
    if not rows:
        raise BookError(f"{path.name} 无观测边")
    return rows


def read_legs(rows, setup):
    seen = {setup.start.name}
    expected = setup.start.name
    legs = []
    for index, row in enumerate(rows):
        label = f"观测 {index + 1}"
        source = station(row["from"], label + ".from")
        target = station(row["to"], label + ".to")
        if source != expected:
            raise BookError(f"{label} 站序断开，应从 {expected} 起测，收到 {source}")
        last = index == len(rows) - 1
        if target == source or (target in seen and not (last and setup.mode == "loop" and target == setup.end.name)):
            raise BookError(f"{label} 重复测站 {target}")
        expected = target
        seen.add(target)
        angle_text = row["azimuth"].strip()
        distance_text = row["distance"].strip()
        angle = bearing(angle_text, label + ".azimuth")
        length = num(distance_text, label + ".distance")
        if length <= 0:
            raise BookError(f"{label} 的水平边长必须大于 0")
        legs.append(Leg(source, target, angle_text, distance_text, angle, length))
    if expected != setup.end.name:
        raise BookError(f"末站 {expected} 与控制终点 {setup.end.name} 不符")
    return legs


def direction(angle):
    """Reflect into one octant so reversed bearings use the same trig pair."""
    quadrant, offset = divmod(angle, Decimal(90))
    acute = min(offset, 90 - offset)
    if acute == 0:
        s, c = Z, ONE
    else:
        rad = radians(float(acute))
        s = Decimal(str(sin(rad)))
        c = s if acute == 45 else Decimal(str(cos(rad)))
    if offset > 45:
        s, c = c, s
    return ((s, c), (c, -s), (-s, -c), (-c, s))[int(quadrant)]


def point(east, north):
    return {"east": fmt(east), "north": fmt(north)}


def adjust(setup, legs):
    perimeter = sum(leg.distance for leg in legs)
    deltas = []
    for leg in legs:
        e, n = direction(leg.azimuth)
        deltas.append((leg.distance * e, leg.distance * n))
    target_e = setup.end.east - setup.start.east
    target_n = setup.end.north - setup.start.north
    error_e = sum(e for e, n in deltas) - target_e
    error_n = sum(n for e, n in deltas) - target_n
    gap = (error_e**2 + error_n**2).sqrt()
    allowance = perimeter / setup.minimum
    rows = []
    raw_e = raw_n = adjusted_e = adjusted_n = Z
    for leg, (de, dn) in zip(legs, deltas):
        weight = leg.distance / perimeter
        ce, cn = -error_e * weight, -error_n * weight
        ae, an = de + ce, dn + cn
        raw_e += de
        raw_n += dn
        adjusted_e += ae
        adjusted_n += an
        cells = (
            leg.source, leg.target, leg.bearing_text, leg.distance_text, setup.unit,
            fmt(leg.azimuth), fmt(weight), fmt(de), fmt(dn), fmt(ce), fmt(cn),
            fmt(ae), fmt(an), fmt(setup.start.east + raw_e), fmt(setup.start.north + raw_n),
            fmt(setup.start.east + adjusted_e), fmt(setup.start.north + adjusted_n),
        )
        rows.append(dict(zip(FIELDS, cells)))
    residual_e = adjusted_e - target_e
    residual_n = adjusted_n - target_n
    summary = {
        "format": "traverse-book/1", "mode": setup.mode, "unit": setup.unit,
        "azimuth_convention": "degrees clockwise from grid north",
        "start_station": setup.start.name, "start": point(setup.start.east, setup.start.north),
        "end_station": setup.end.name, "target": point(setup.end.east, setup.end.north),
        "leg_count": len(legs), "total_length": fmt(perimeter),
        "raw_end": point(setup.start.east + raw_e, setup.start.north + raw_n),
        "raw_misclosure": point(error_e, error_n), "linear_misclosure": fmt(gap),
        "ratio_denominator": fmt(perimeter / gap) if gap else None,
        "zero_misclosure": gap == 0, "minimum_ratio": fmt(setup.minimum),
        "allowed_misclosure": fmt(allowance), "raw_quality": "PASS" if gap <= allowance else "FAIL",
        "adjusted_end": point(setup.start.east + adjusted_e, setup.start.north + adjusted_n),
        "adjusted_residual": point(residual_e, residual_n),
    }
    return rows, summary


def dump_json(path, data):
    with path.open("w", encoding="utf-8") as dest:
        json.dump(data, dest, indent=2, ensure_ascii=False, allow_nan=False)
        dest.write("\n")


def export(folder, control, rows, summary):
    if folder.exists() or folder.is_symlink():
        raise BookError(f"输出目录已存在，请选择新目录：{folder}")
    folder.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder.parent) as tmp:
        stage = Path(tmp) / "book"
        stage.mkdir()
        dump_json(stage / "control.json", control)
        dump_json(stage / "summary.json", summary)
        with (stage / "legs.csv").open("w", encoding="utf-8", newline="") as dest:
            writer = csv.DictWriter(dest, fieldnames=FIELDS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        stage.rename(folder)


def build(control_path, observations_path):
    control = load_json(control_path, control=True)
    setup = Setup.read(control)
    legs = read_legs(read_rows(observations_path, OBS), setup)
    rows, summary = adjust(setup, legs)
    return control, rows, summary


def verify(folder):
    setup = Setup.read(load_json(folder / "control.json", control=True))
    saved = read_rows(folder / "legs.csv", FIELDS)
    rows, summary = adjust(setup, read_legs(saved, setup))
    for line, (expected, actual) in enumerate(zip(rows, saved), start=2):
        for field in FIELDS:
            if expected[field] != actual[field]:
                raise BookError(f"legs.csv 第 {line} 行 {field} 不一致，应为 {expected[field]}")
    # Python equates False with 0 and int with equal-valued float. The export
    # has a typed JSON contract, so compare sorted serializations.
    saved_summary = json.dumps(load_json(folder / "summary.json"), sort_keys=True, allow_nan=False)
    if saved_summary != json.dumps(summary, sort_keys=True, allow_nan=False):
        raise BookError("summary.json 与观测重算结果不一致")
    return summary


def compare(control, original, revised):
    _, old_rows, old = build(control, original)
    _, new_rows, new = build(control, revised)
    if [(r["from"], r["to"]) for r in old_rows] != [(r["from"], r["to"]) for r in new_rows]:
        raise BookError("比较版本必须沿用相同测站及顺序")
    changes = []
    for a, b in zip(old_rows, new_rows):
        def delta(field):
            return Decimal(b[field]) - Decimal(a[field])
        changes.append({
            "from": a["from"], "to": a["to"],
            "changed_observation": bool(delta("azimuth_deg") or delta("distance")),
            "before_observation": [a["azimuth"], a["distance"]],
            "after_observation": [b["azimuth"], b["distance"]],
            "raw_shift": point(delta("raw_E"), delta("raw_N")),
            "adjusted_shift": point(delta("adjusted_E"), delta("adjusted_N")),
        })
    return {"format": "traverse-revision/1", "unit": old["unit"],
            "before": old, "after": new, "stations": changes}


def describe(book):
    unit = book["unit"]
    def short(value, places):
        number = Decimal(value)
        if number and abs(number) < Decimal(1).scaleb(-places):
            return f"{number:.3E}"
        return f"{number:.{places}f}"
    def readable(key, places=3):
        v = book[key]
        return f"({short(v['east'], places)}, {short(v['north'], places)}) {unit}"
    ratio = book["ratio_denominator"]
    ratio_text = "零闭合差" if ratio is None else f"1:{short(ratio, 1)}"
    return "\n".join((
        f"{book['start_station']} → {book['end_station']} | {book['leg_count']} 边 | {book['total_length']} {unit}",
        f"观测终点 E,N {readable('raw_end')}  控制终点 {readable('target')}",
        f"调整前闭合差 E,N {readable('raw_misclosure', 6)}  长度 {short(book['linear_misclosure'], 6)} {unit}",
        f"原始质量 {book['raw_quality']}  {ratio_text}  最低 1:{book['minimum_ratio']}  允许 {short(book['allowed_misclosure'], 6)} {unit}",
        f"调整后终点 E,N {readable('adjusted_end')}  残差 {readable('adjusted_residual', 6)}",
    ))


def main(argv=None):
    parser = argparse.ArgumentParser(description="已定向平面导线的 Bowditch 平差工作底稿")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("adjust", help="生成逐边 CSV、控制文件及闭合摘要")
    run.add_argument("control", type=Path, help="控制点及验收阈值 JSON")
    run.add_argument("observations", type=Path, help="已定向水平观测 CSV")
    run.add_argument("--out", type=Path, required=True, help="新建的报告目录")
    check = commands.add_parser("verify", help="读回已导出的底稿，重算表格和摘要")
    check.add_argument("folder", type=Path)
    diff = commands.add_parser("compare", help="在同一控制点系下比较两版观测与逐站位移")
    for name in ("control", "original", "revised"):
        diff.add_argument(name, type=Path)
    args = parser.parse_args(argv)
    try:
        with localcontext() as ctx:
            ctx.prec = 50
            if args.command == "compare":
                result = compare(args.control, args.original, args.revised)
                print(json.dumps(result, indent=2, ensure_ascii=False))
                return 0
            if args.command == "adjust":
                control, rows, summary = build(args.control, args.observations)
                export(args.out, control, rows, summary)
            else:
                summary = verify(args.folder)
                print("读回通过：逐边 CSV 与摘要均与重新计算一致。")
            print(describe(summary))
            return int(args.command == "adjust" and summary["raw_quality"] == "FAIL")
    except (BookError, OSError, ValueError, csv.Error, DecimalException) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
