"""按实物卷的几何尺寸生成带估算依据的编目表。"""
import argparse
import csv
import io
import os
from decimal import Decimal, InvalidOperation, ROUND_FLOOR, ROUND_CEILING, getcontext
from pathlib import Path
import sys
import tempfile

getcontext().prec = 64
D = Decimal
PI = D("3.141592653589793238462643383")
SCALE = {"in": D("25.4"), "mm": D(1)}
FRAMES_PER_FOOT = {"regular8": 80, "super8": 72, "16mm": 40, "35mm-4perf": 16}
FIELDS = "reel_id,gauge,unit,pack_lo,pack_hi,core_lo,core_hi,pitch_lo_um,pitch_hi_um,fps,basis".split(",")
RESULTS = "scenario_fps,frames_per_ft,m_lo,m_hi,ft_lo,ft_hi,sec_lo,sec_hi,condition".split(",")


def positive(value, label):
    try:
        number = D(value)
    except InvalidOperation:
        raise ValueError(f"{label} 应填十进制数") from None
    if not number.is_finite() or not D("1e-6") <= number <= D("1e6"):
        raise ValueError(f"{label} 超出可计算范围 0.000001–1000000")
    return number


def interval(row, low, high):
    a, b = positive(row[low], low), positive(row[high], high)
    if a > b:
        raise ValueError(f"{low} 大于 {high}")
    return a, b


def formatted(pair, quantum):
    return [format(n.quantize(D(quantum), rounding=mode), "f")
            for n, mode in zip(pair, (ROUND_FLOOR, ROUND_CEILING))]


def length_m(pack, core, pitch):
    # mm² / µm numerically equals m. Difference of squares avoids cancellation.
    return PI * max(D(0), pack-core) * (pack+core) / (4*pitch)


def diameters_mm(row):
    unit = row["unit"]
    if unit not in SCALE:
        raise ValueError("unit 应为 mm 或 in")
    p, q = (v*SCALE[unit] for v in interval(row, "pack_lo", "pack_hi"))
    c, d = (v*SCALE[unit] for v in interval(row, "core_lo", "core_hi"))
    if q < c:
        raise ValueError("片包上限小于芯外径下限，请核查测点")
    return p, q, c, d


def estimate(row):
    if not row["basis"]:
        raise ValueError("basis 缺少测量和有效层厚的依据")
    gauge = row["gauge"]
    if gauge not in FRAMES_PER_FOOT and gauge != "unknown":
        raise ValueError(f"未知片规 {gauge}")
    p, q, c, d = diameters_mm(row)
    t, u = interval(row, "pitch_lo_um", "pitch_hi_um")
    metres = length_m(p, d, u), length_m(q, c, t)
    feet = [m / D(".3048") for m in metres]
    condition = "可为空卷" if p <= d else "估算"
    if metres[1] == 0:
        condition = "空卷"
    fps_list = [positive(v, "fps") for v in row["fps"].split("|")] if row["fps"] else []
    if len(set(fps_list)) != len(fps_list):
        raise ValueError("fps 含重复情景")
    frames = FRAMES_PER_FOOT.get(gauge)
    if not frames and fps_list:
        raise ValueError("unknown 片规不能换算时长，请留空 fps")
    for fps in fps_list or [None]:
        seconds = formatted([f*frames/fps for f in feet], "1") if fps else ["", ""]
        yield [row[k] for k in FIELDS] + [str(fps or ""), frames or ""] + formatted(metres, ".01") + formatted(feet, ".1") + seconds + [condition]


REF_FIELDS = ("reference_id,stock_group,unit,pack_lo,pack_hi,core_lo,core_hi,"
              "length_unit,length_lo,length_hi,source,scope").split(",")
PITCH_FIELDS = ["pitch_lo_um", "pitch_hi_um"]
LINKED_FIELDS = [k for k in FIELDS if k not in PITCH_FIELDS] + ["reference_id", "stock_group"]


def calibration(source):
    reader = csv.DictReader(source, strict=True)
    if sorted(reader.fieldnames or ()) != sorted(REF_FIELDS):
        raise ValueError("参考卷表头须含 " + ",".join(REF_FIELDS))
    refs = {}
    for raw in reader:
        try:
            if None in raw or None in raw.values():
                raise ValueError("列数与表头不同")
            ref = {k: v.strip() for k, v in raw.items()}
            if not all(ref.values()):
                raise ValueError("参考卷号、测量、来源与适用条件须齐全")
            key = ref["reference_id"]
            if key in refs:
                raise ValueError(f"参考卷号 {key} 重复")
            p, q, c, d = diameters_mm(ref)
            if p <= d:
                raise ValueError("参考卷片包下限须大于芯上限才能给出正层厚")
            a, b = interval(ref, "length_lo", "length_hi")
            units = {"m": D(1), "ft": D(".3048")}
            if ref["length_unit"] not in units:
                raise ValueError("计长单位应为 m 或 ft")
            scale = units[ref["length_unit"]]
            # Cross-sectional area in mm² divided by metres gives pitch in µm.
            lo = PI*(p-d)*(p+d)/(4*b*scale)
            hi = PI*(q-c)*(q+c)/(4*a*scale)
            pitch = formatted((lo, hi), ".000001")
            for field, value in zip(PITCH_FIELDS, pitch):
                positive(value, field)
                ref[field] = value
            refs[key] = ref
        except ValueError as exc:
            raise ValueError(f"参考卷第 {reader.line_num} 行：{exc}") from None
    if not refs:
        raise ValueError("参考表没有已计长样卷")
    return refs


def calibration_sheet(refs):
    out = io.StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=REF_FIELDS+PITCH_FIELDS)
    writer.writeheader()
    writer.writerows(refs.values())
    return out.getvalue()


def apply_reference(row, refs):
    ref = refs.get(row["reference_id"])
    if ref is None or ref["stock_group"] != row["stock_group"]:
        raise ValueError("未找到同 stock_group 的指定参考卷")
    if not row["basis"]:
        raise ValueError("缺少目标卷的测量依据")
    for field in PITCH_FIELDS:
        row[field] = ref[field]
    row["basis"] += (
        f" | 校准 {ref['reference_id']}，组 {ref['stock_group']}，"
        f"片包 {ref['pack_lo']}–{ref['pack_hi']}、芯 {ref['core_lo']}–{ref['core_hi']} {ref['unit']}，"
        f"已计长 {ref['length_lo']}–{ref['length_hi']} {ref['length_unit']}，"
        f"来源 {ref['source']}，适用条件 {ref['scope']}"
    )


def catalog(source, refs=None):
    reader = csv.DictReader(source, strict=True)
    fields = LINKED_FIELDS if refs is not None else FIELDS
    if sorted(reader.fieldnames or ()) != sorted(fields):
        raise ValueError("表头须各含一列 " + ",".join(fields))
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\r\n")
    writer.writerow(FIELDS + RESULTS)
    seen = set()
    for raw in reader:
        try:
            if None in raw or None in raw.values():
                raise ValueError("列数与表头不同")
            row = {k:v.strip() for k, v in raw.items()}
            reel = row["reel_id"]
            if not reel or reel in seen:
                raise ValueError("卷号缺失或重复")
            seen.add(reel)
            if refs is not None:
                apply_reference(row, refs)
            writer.writerows(estimate(row))
        except ValueError as exc:
            raise ValueError(f"第 {reader.line_num} 行，卷 {raw.get('reel_id')!r}：{exc}") from None
    if not seen:
        raise ValueError("缺少卷记录")
    return buffer.getvalue()


def verified_rows(source):
    reader = csv.DictReader(source, strict=True)
    expected_header = FIELDS + RESULTS
    if sorted(reader.fieldnames or ()) != sorted(expected_header):
        raise ValueError("核对需要完整的已导出表头")
    records = {}
    for row in reader:
        if None in row or None in row.values() or not row["reel_id"]:
            raise ValueError(f"清单第 {reader.line_num} 行字段不全")
        key = row["reel_id"], row["scenario_fps"]
        if key in records:
            raise ValueError(f"重复的卷号/速度 {key!r}")
        records[key] = row
    if not records:
        raise ValueError("清单没有记录")
    return records


def verify(source, original=None, refs=None):
    actual = verified_rows(source)
    if original is None:
        # Reconstruct one bench entry per physical reel from the carried inputs.
        base = {}
        for (reel, _), row in actual.items():
            base.setdefault(reel, {field: row[field] for field in FIELDS})
        expected = {}
        for reel, row in base.items():
            for values in estimate(row):
                full = dict(zip(FIELDS + RESULTS, map(str, values)))
                expected[reel, full["scenario_fps"]] = full
    else:
        expected = verified_rows(io.StringIO(catalog(original, refs), newline=""))
    for key in sorted(expected.keys() | actual.keys()):
        if key not in actual:
            raise ValueError(f"清单缺少卷号/速度 {key!r}")
        if key not in expected:
            raise ValueError(f"清单多出卷号/速度 {key!r}")
        for field in FIELDS + RESULTS:
            if actual[key][field] != expected[key][field]:
                raise ValueError(f"卷号/速度 {key!r} 的 {field} 不符："
                                 f"清单 {actual[key][field]!r}，应为 {expected[key][field]!r}")
    return f"核对通过：{len(set(reel for reel, _ in actual))} 卷，{len(actual)} 个情景。"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("measurements", type=Path, help="UTF-8 测量 CSV")
    parser.add_argument("-o", "--output", type=Path, help="完整生成后替换目标 CSV，默认输出到终端")
    parser.add_argument("--verify", action="store_true", help="复核已导出清单")
    parser.add_argument("--against", type=Path, help="复核时与原始测量底稿逐项比对")
    parser.add_argument("--calibrate", action="store_true", help="从已计长参考卷求有效层厚，输出校准表")
    parser.add_argument("--references", type=Path, help="对关联底稿应用指定的已计长参考卷 CSV")
    args = parser.parse_args()
    if args.calibrate and (args.verify or args.references):
        parser.error("--calibrate 单独处理已计长参考卷表")
    if args.verify and args.references and not args.against:
        parser.error("复核参考来源时须提供 --against 关联底稿")
    if args.against and not args.verify:
        parser.error("--against 须配合 --verify")
    if args.verify and args.output:
        parser.error("复核时不写输出文件")
    tmp = None
    try:
        inputs = [path.resolve() for path in (args.measurements, args.references) if path]
        if args.output and args.output.resolve() in inputs:
            raise ValueError("输出路径与测量底稿相同")
        refs = None
        if args.references:
            with args.references.open(encoding="utf-8-sig", newline="") as ref_source:
                refs = calibration(ref_source)
        with args.measurements.open(encoding="utf-8-sig", newline="") as source:
            if args.verify:
                if args.against:
                    with args.against.open(encoding="utf-8-sig", newline="") as original:
                        print(verify(source, original, refs))
                else:
                    print(verify(source))
                return
            result = calibration_sheet(calibration(source)) if args.calibrate else catalog(source, refs)
        if args.output:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="", dir=args.output.parent,
                                             delete=False) as handle:
                tmp = Path(handle.name)
                handle.write(result)
            os.replace(tmp, args.output)
        else:
            sys.stdout.write(result)
    except (ValueError, csv.Error, OSError) as exc:
        parser.exit(2, f"无法生成目录：{exc}\n")
    finally:
        if tmp:
            tmp.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
