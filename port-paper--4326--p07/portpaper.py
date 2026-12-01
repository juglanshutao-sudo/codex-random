"""Read two-port Touchstone 1.x scattering parameters and build a measurement sheet."""
from __future__ import annotations

import argparse
import cmath
import csv
from dataclasses import dataclass
import hashlib
import math
import os
from pathlib import Path
import re
import sys
import tempfile

from coherent import write_check


@dataclass(frozen=True)
class Options:
    unit: str
    form: str
    ohms: float


@dataclass(frozen=True)
class Point:
    line: int
    hz: float
    s11: complex
    s12: complex
    s21: complex
    s22: complex


UNITS = {"HZ": 1, "KHZ": 1e3, "MHZ": 1e6, "GHZ": 1e9}
NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[Ee][+-]?[0-9]+)?")


def number(word):
    if not NUMBER.fullmatch(word) or not math.isfinite(value := float(word)):
        raise ValueError(f"无效或超出范围的数值 {word!r}")
    return value


def options(words):
    values = {}
    tokens = iter(words.upper().split())
    for token in tokens:
        if token in UNITS:
            key, value = "unit", token
        elif token in ("MA", "DB", "RI"):
            key, value = "form", token
        elif token == "S":
            key, value = "parameter", token
        elif token == "R":
            key, value = "ohms", number(next(tokens, ""))
            if value <= 0:
                raise ValueError("参考阻抗必须为正")
        else:
            raise ValueError(f"不支持选项 {token}，仅接收双端口 S 参数")
        if key in values:
            raise ValueError(f"选项重复 {token}")
        values[key] = value
    return Options(values.get("unit", "GHZ"), values.get("form", "MA"), values.get("ohms", 50.0))


def component(a, b, form):
    second = number(b)
    if form == "DB" and a.lower() == "-inf":
        return 0j
    first = number(a)
    if form == "RI":
        return complex(first, second)
    if form == "MA" and first < 0:
        raise ValueError("MA 的幅度必须非负")
    magnitude = 10 ** (first / 20) if form == "DB" else first
    if form == "DB" and magnitude == 0:
        raise ValueError("DB 幅度超出浮点范围")
    return cmath.rect(magnitude, math.radians(math.remainder(second, 360)))


def parse(source):
    config = None
    points = []
    for line, raw in enumerate(source.splitlines(), 1):
        try:
            if raw.lstrip().lower().startswith("! port impedance"):
                raise ValueError("不支持仪器注释中单独指定的端口阻抗")
            record = raw.partition("!")[0].strip()
            if not record:
                continue
            if record.startswith("["):
                raise ValueError("不支持 Touchstone 2.x 关键字")
            if record.startswith("#"):
                if config is not None:
                    raise ValueError("选项行重复")
                config = options(record[1:])
                continue
            if config is None:
                raise ValueError("数据前缺少 # 选项行")
            words = record.split()
            if len(words) != 9:
                raise ValueError("每个双端口频点需要九列，不能解析噪声段或拆行记录")
            hz = number(words[0]) * UNITS[config.unit]
            if not math.isfinite(hz) or hz < 0 or (points and hz <= points[-1].hz):
                raise ValueError("换算后的 Hz 必须有限、非负并严格递增")
            s11, s21, s12, s22 = (component(words[i], words[i+1], config.form) for i in (1, 3, 5, 7))
            point = Point(line, hz, s11, s12, s21, s22)
            if not all(math.isfinite(abs(x)) for x in (s11, s12, s21, s22, s21 - s12)):
                raise ValueError("幅度或互易偏差超出浮点范围")
            points.append(point)
        except (ValueError, OverflowError) as exc:
            raise ValueError(f"第 {line} 行：{exc}") from exc
    if not points:
        raise ValueError("没有双端口频点")
    return config, points


def return_loss(s):
    magnitude = abs(s)
    return -20 * math.log10(magnitude) if magnitude else math.inf


def metrics(point):
    return return_loss(point.s11), return_loss(point.s22), abs(point.s21 - point.s12)


def display(value):
    if value == 0:
        return "0"
    return format(value, ".17g")


def export(folder, name, digest, config, points, min_rl, max_delta, passivity_tol=None):
    worst = [None, None, None]
    counts = [0, 0, 0]
    keys = ("rl1_db", "rl2_db", "reciprocity_abs")
    with (folder / "normalized.s2p").open("w", encoding="ascii") as matrix, \
         (folder / "points.csv").open("w", encoding="utf-8", newline="") as samples, \
         (folder / "witnesses.csv").open("w", encoding="utf-8", newline="") as anomalies:
        matrix.write(f"# Hz S RI R {display(config.ohms)}\n! Hz S11 S21 S12 S22; each real imaginary\n")
        csv_points = csv.writer(samples)
        csv_witness = csv.writer(anomalies)
        csv_points.writerow(["source_line", "frequency_hz", "s11_re", "s11_im", "s12_re", "s12_im",
                             "s21_re", "s21_im", "s22_re", "s22_im", *keys])
        csv_witness.writerow(["source_line", "frequency_hz", "metric", "observed", "operator", "threshold"])
        for p in points:
            raw = (p.s11, p.s21, p.s12, p.s22)
            matrix.write(" ".join(display(v) for v in (p.hz, *(v for s in raw for v in (s.real,s.imag)))) + "\n")
            ordered = (p.s11, p.s12, p.s21, p.s22)
            metrics_here = metrics(p)
            csv_points.writerow([p.line, display(p.hz), *(display(v) for s in ordered for v in (s.real,s.imag)),
                                 *(display(v) for v in metrics_here)])
            for i, value in enumerate(metrics_here):
                is_rl = i < 2
                if worst[i] is None or (value < worst[i][0] if is_rl else value > worst[i][0]):
                    worst[i] = (value, p)
                threshold = min_rl if is_rl else max_delta
                if value < threshold if is_rl else value > threshold:
                    counts[i] += 1
                    csv_witness.writerow([p.line, display(p.hz), keys[i], display(value),
                                          "<" if is_rl else ">", display(threshold)])
    report = ["# 双口测量单", "", f"原始文件名（转义） {ascii(name)}", "", f"SHA-256 `{digest}`", "",
              f"输入为 {config.unit} / S / {config.form}，两端参考阻抗 {config.ohms:g} Ω。",
              f"共 {len(points)} 个频点，从 {points[0].hz:g} Hz 到 {points[-1].hz:g} Hz。", "",
              "| 复核项 | 判据 | 越限频点 | 最差值 | 对应 Hz | 源行 |",
              "|---|---|---:|---:|---:|---:|"]
    for i, (value, p) in enumerate(worst):
        criterion = f"< {display(min_rl)} dB" if i < 2 else f"> {display(max_delta)}"
        label = ("端口 1 回损 / dB", "端口 2 回损 / dB", "复数互易偏差")[i]
        report.append(f"| {label} | {criterion} | {counts[i]} | {display(value)} | {display(p.hz)} | {p.line} |")
    report.extend(["", "回损为 −20 log₁₀|Sᵢᵢ|，零反射记作 inf。互易偏差为 |S₂₁ − S₁₂|，无量纲。",
                   "阈值相等时通过。最差值并列时显示频率最低的一点。判据用于筛选复核，解释需结合器件及测量不确定度。", "",
                   "逐点矩阵及指标见 points.csv，逐项越限见 witnesses.csv，Hz / RI 规范化档见 normalized.s2p。"])
    if passivity_tol is not None:
        report.extend(["", write_check(folder, points, passivity_tol)])
    (folder / "report.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    return sum(counts)


def main():
    parser = argparse.ArgumentParser(description="将两端口 Touchstone 1.x S 参数归一化并生成测量单。")
    parser.add_argument("input", type=Path, help="输入 .s2p 测量")
    parser.add_argument("out", type=Path, help="新的输出目录，父目录应已存在")
    parser.add_argument("--min-rl-db", type=float, default=10, help="两端回损下限，默认 10 dB")
    parser.add_argument("--max-delta", type=float, default=.01, help="复数互易偏差上限，默认 0.01")
    parser.add_argument("--passivity-tol", type=float, help="另以 1+给定容差筛查最大奇异值")
    args = parser.parse_args()
    if args.passivity_tol is not None and (not math.isfinite(args.passivity_tol) or args.passivity_tol < 0):
        parser.error("无源筛查的容差必须非负且有限")
    if not math.isfinite(args.min_rl_db) or not math.isfinite(args.max_delta) or args.max_delta < 0:
        parser.error("阈值必须有限，互易偏差上限必须非负")
    try:
        if args.input.suffix.lower() != ".s2p":
            raise ValueError("输入需要 .s2p 扩展名")
        if os.path.lexists(args.out):
            raise ValueError("输出目录已存在，请选择新的目录")
        data = args.input.read_bytes()
        config, points = parse(data.decode("utf-8-sig"))
        with tempfile.TemporaryDirectory(dir=args.out.parent) as staging:
            bundle = Path(staging) / "sheet"
            bundle.mkdir()
            total = export(bundle, args.input.name, hashlib.sha256(data).hexdigest(),
                           config, points, args.min_rl_db, args.max_delta, args.passivity_tol)
            bundle.rename(args.out)
        print(f"{len(points)} 个频点，{total} 条越限记录。测量单写入 {args.out}")
    except (ValueError, OSError) as exc:
        print(f"无法生成测量单：{exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
