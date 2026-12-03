"""Exploratory calibration sensitivity from frozen, readable detector profiles."""
import gzip
from statistics import median
import numpy as np

from optics import corrected_inversion, inverse, peak_triplet


def evaluate(directory):
    factors = (0.5, 0.9, 1., 1.1, 1.5, 2.2)
    results = []
    for n in (1.30, 1.33, 1.36, 1.40):
        for generated in (0.05, 0.15, 0.4, 0.8):
            path = directory / "profiles" / f"n{n:.2f}_sigma{generated:.2f}.csv.gz"
            with gzip.open(path, "rt") as stream:
                x, y = np.loadtxt(stream, skiprows=1, delimiter=",").T
            peak, _ = peak_triplet(x, y)
            baseline = inverse(peak)
            for factor in factors:
                assumed = factor * generated
                corrected_angle, estimate = corrected_inversion(peak, assumed)
                results.append(dict(n=n, generated_sigma_deg=generated, scale_factor=factor,
                                    assumed_sigma_deg=assumed, observed_peak_deg=peak,
                                    baseline_n=baseline, corrected_deg=corrected_angle,
                                    corrected_n=estimate, baseline_abs=abs(baseline-n),
                                    corrected_abs=abs(estimate-n)))

    summary = []
    for factor in factors:
        group = [r for r in results if r["scale_factor"] == factor]
        raw = median(r["baseline_abs"] for r in group)
        corrected = median(r["corrected_abs"] for r in group)
        summary.append(dict(scale_factor=factor, conditions=len(group), median_baseline_abs=raw,
                            median_corrected_abs=corrected, median_error_ratio=corrected/raw,
                            worsened_conditions=sum(r["corrected_abs"] > r["baseline_abs"] for r in group)))
    return results, summary


def format_report(summary):
    lines = ["# 仪器宽度标定误差如何改变反演结果？", "",
             "审查后探索性实验。重新打开预注册实验的 16 条归档谱线，固定每条谱线、探测峰和基线，"
             "只改变折叠校正所用的标准差。倍率是反演假定的 σ 除以生成谱线的 σ。", "",
             "| σ 倍率 | 直接反演中位绝对误差 | 校正中位绝对误差 | 两者之比（校正 / 直接） | 校正误差增大的格数 |",
             "|---:|---:|---:|---:|---:|"]
    for r in summary:
        lines.append(f"| {r['scale_factor']:g} | {r['median_baseline_abs']:.7g} | "
                     f"{r['median_corrected_abs']:.7g} | {r['median_error_ratio']:.6f} "
                     f"| {r['worsened_conditions']}/{r['conditions']} |")
    lines += ["", "倍率 1 的微小舍入差来自归档谱线的 11 位有效数字。"
              "倍率是人为设置的灵敏度试验值，实际仪器宽度的误差分布仍需独立标定。", ""]
    return "\n".join(lines)
