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


def estimate(row):
    if not row["basis"]:
        raise ValueError("basis 缺少测量和有效层厚的依据")
    gauge, unit = row["gauge"], row["unit"]
    if gauge not in FRAMES_PER_FOOT and gauge != "unknown":
        raise ValueError(f"未知片规 {gauge}")
    if unit not in SCALE:
        raise ValueError("unit 应为 mm 或 in")
    p, q = (v*SCALE[unit] for v in interval(row, "pack_lo", "pack_hi"))
    c, d = (v*SCALE[unit] for v in interval(row, "core_lo", "core_hi"))
    t, u = interval(row, "pitch_lo_um", "pitch_hi_um")
    if q < c:
        raise ValueError("片包上限小于芯外径下限，请核查测点")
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


def catalog(source):
    reader = csv.DictReader(source, strict=True)
    if reader.fieldnames is None or sorted(reader.fieldnames) != sorted(FIELDS):
        raise ValueError("表头须各含一列 " + ",".join(FIELDS))
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\n")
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
            writer.writerows(estimate(row))
        except ValueError as exc:
            raise ValueError(f"第 {reader.line_num} 行，卷 {raw.get('reel_id')!r}：{exc}") from None
    if not seen:
        raise ValueError("缺少卷记录")
    return buffer.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("measurements", type=Path, help="UTF-8 测量 CSV")
    parser.add_argument("-o", "--output", type=Path, help="完整生成后替换目标 CSV，默认输出到终端")
    args = parser.parse_args()
    tmp = None
    try:
        if args.output and args.output.resolve() == args.measurements.resolve():
            raise ValueError("输出路径与测量底稿相同")
        with args.measurements.open(encoding="utf-8-sig", newline="") as source:
            result = catalog(source)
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
