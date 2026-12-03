#!/usr/bin/env python3
"""可复现的一维污染半变异实验。运行 --help 查看命令。"""
import argparse
import csv
import json
import math
import sys
from pathlib import Path
from random import Random
from statistics import fmean, median

from core import boundary_pairs, estimate, estimate_differences, profile, shifted, shifted_pairs

N, RHO, LAST_LAG = 256, .8, 12
CASES = {
    "clean": (128, 1, 0),
    "mid5": (128, 1, 5),
    "mid10": (128, 1, 10),
    "mid15": (128, 1, 15),
    "edge15": (0, 1, 15),
    "block15": (126, 5, 15),
}
LAGS = range(1, LAST_LAG + 1)


def pct(sorted_values, quantile):
    at = (len(sorted_values) - 1) * quantile
    lo = int(at)
    return sorted_values[lo] + (at - lo) * (sorted_values[math.ceil(at)] - sorted_values[lo])


def summarize(scores, bootstrap, seed):
    m = [x for x, _ in scores]
    c = [y for _, y in scores]
    rng = Random(seed)
    draws = []
    for _ in range(bootstrap):
        rows = rng.choices(scores, k=len(scores))
        draws.append(1 - median(y for x, y in rows) / median(x for x, y in rows))
    draws.sort()
    return {
        "median_mae_m": median(m), "median_mae_ch": median(c),
        "reduction": 1 - median(c) / median(m),
        "ci025": pct(draws, .025), "ci975": pct(draws, .975),
        "median_paired_m_minus_ch": median(x - y for x, y in scores),
        "ch_wins": sum(y < x for x, y in scores),
    }


def save_table(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(fields)
        writer.writerows(rows)


def structure_score(curves, start, width, amplitude):
    """Score the same estimates against E[mean((Z[j]-Z[i])**2)/2] by lag."""
    targets = []
    for h in LAGS:
        crossings = len(boundary_pairs(N, h, start, width))
        targets.append(1 - RHO**h + crossings * amplitude**2 / (2 * (N - h)))
    scores = []
    for estimates in zip(*curves):
        deviations = [(abs(m - truth), abs(c - truth))
                      for (m, c), truth in zip(estimates, targets)]
        scores.append(tuple(fmean(series) for series in zip(*deviations)))
    return targets, scores


def run(args):
    if args.reps < 2 or args.bootstrap < 2:
        raise ValueError("剖面数与 bootstrap 次数均须至少为 2")
    target = args.out
    target.mkdir(parents=True, exist_ok=True)
    scores = {name: [] for name in CASES}
    curves = {name: [[] for _ in LAGS] for name in CASES}
    source = []
    for rep in range(args.reps):
        clean = profile(N, RHO, args.seed + rep)
        if rep == 0:
            source = clean
        for name, (start, width, amplitude) in CASES.items():
            values = shifted(clean, start, width, amplitude)
            errors = []
            for h in LAGS:
                pair = estimate(values, h)
                curves[name][h - 1].append(pair)
                truth = 1 - RHO ** h
                errors.append([abs(v - truth) for v in pair])
            scores[name].append(tuple(fmean(series) for series in zip(*errors)))

    seed = args.seed + 10**9
    summaries = {name: summarize(rows, args.bootstrap, seed) for name, rows in scores.items()}
    manifest = {"n": N, "rho": RHO, "last_lag": LAST_LAG, "reps": args.reps,
                "profile_seed": args.seed, "bootstrap_seed": seed, "bootstrap_draws": args.bootstrap,
                "cases_start_width_shift": CASES, "primary_case": "mid15", "threshold": .35,
                "primary_met": summaries["mid15"]["reduction"] >= .35}
    (target / "experiment.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    save_table(target / "summary.csv", ["case", *summaries["clean"]],
               ((name, *v.values()) for name, v in summaries.items()))
    save_table(target / "profiles.csv", ["case", "rep", "seed", "mae_m", "mae_ch"],
               ((name, i, args.seed + i, *row) for name, rows in scores.items()
                for i, row in enumerate(rows)))
    save_table(target / "example.csv", ["value"], ((value,) for value in source))
    lag_rows = []
    for name, (start, width, amplitude) in CASES.items():
        for h, estimates in zip(LAGS, curves[name]):
            crossing = len(boundary_pairs(N, h, start, width)) if amplitude else 0
            lag_rows.append((name, h, N - h, crossing, 1 - RHO ** h,
                             *[fmean(series) for series in zip(*estimates)]))
    save_table(target / "lags.csv", ["case", "lag", "pairs", "changed_pairs", "truth", "mean_m", "mean_ch"],
               lag_rows)
    target_rows = []
    target_curves = []
    structure_rows = []
    for name, params in CASES.items():
        targets, alternative = structure_score(curves[name], *params)
        target_rows.append((name, "clean_field", *summaries[name].values()))
        target_rows.append((name, "structure_included", *summarize(alternative, args.bootstrap, seed).values()))
        target_curves.extend((name, h, 1 - RHO**h, t) for h, t in zip(LAGS, targets))
        structure_rows.extend((name, i, args.seed + i, *row) for i, row in enumerate(alternative))
    save_table(target / "target_summary.csv", ["case", "target", *summaries["clean"]], target_rows)
    save_table(target / "target_lags.csv", ["case", "lag", "clean_field", "structure_included"], target_curves)
    save_table(target / "structure_profiles.csv", ["case", "rep", "seed", "mae_m", "mae_ch"], structure_rows)
    primary = summaries["mid15"]
    print(f"mid15: R={primary['reduction']:.6f}, "
          f"95% paired bootstrap [{primary['ci025']:.6f}, {primary['ci975']:.6f}]; "
          f"replicates={args.reps}, seed={args.seed}; files: {target}")


def inspect(args):
    with args.input.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != ["value"]:
            raise ValueError("输入 CSV 第一行须为 value，后续每行一个有限值")
        values = []
        for row in reader:
            try:
                if None in row:
                    raise ValueError
                value = float(row["value"])
                if not math.isfinite(value):
                    raise ValueError
                values.append(value)
            except (ValueError, TypeError):
                raise ValueError(f"CSV 第 {reader.line_num} 行需要一个有限数值") from None
    if not 1 <= args.lag < len(values):
        raise ValueError("最大滞后须介于 1 与测点数减一之间")
    start = len(values) // 2 if args.start is None else args.start
    if start < 0 or args.width < 1 or start + args.width > len(values) or not math.isfinite(args.shift):
        raise ValueError("污染区间必须在剖面内，宽度须为正整数，偏移须有限")
    if args.pairs_at is not None and not 1 <= args.pairs_at <= args.lag:
        raise ValueError("--pairs-at 需要介于 1 与最大滞后之间")
    writer = csv.writer(sys.stdout, lineterminator="\n")
    if args.pairs_at is not None:
        details = [(i, j, original, altered, int(original != altered))
                   for i, j, boundary, original, altered in
                   shifted_pairs(values, args.pairs_at, start, args.width, args.shift) if boundary]
        writer.writerow(["i", "j", "clean_difference_j_minus_i", "altered_difference_j_minus_i",
                         "changed_in_float"])
        writer.writerows(details)
        return
    table = []
    for h in range(1, args.lag + 1):
        pairs = list(shifted_pairs(values, h, start, args.width, args.shift))
        before = [abs(original) for _, _, _, original, _ in pairs]
        after = [abs(altered) for _, _, _, _, altered in pairs]
        boundaries = sum(boundary for _, _, boundary, _, _ in pairs)
        changed = sum(original != altered for _, _, _, original, altered in pairs)
        table.append([h, len(pairs), boundaries, changed, *estimate_differences(before),
                      *estimate_differences(after)])
    writer.writerow(["lag", "pairs", "boundary_pairs", "changed_pairs", "clean_m", "clean_ch",
                     "altered_m", "altered_ch"])
    writer.writerows(table)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    runner = commands.add_parser("experiment", help="生成模拟剖面并比较污染情形")
    runner.add_argument("--reps", type=int, default=200, help="独立剖面数")
    runner.add_argument("--seed", type=int, default=71302, help="基础随机种子")
    runner.add_argument("--bootstrap", type=int, default=999, help="按剖面的配对重抽样次数")
    runner.add_argument("--out", type=Path, default=Path("results"), help="结果目录")
    viewer = commands.add_parser("inspect", help="对等距实测或模拟 CSV 改变局部测点")
    viewer.add_argument("input", type=Path)
    viewer.add_argument("--start", type=int, help="从零开始的首个污染索引，默认中点")
    viewer.add_argument("--width", type=int, default=1, help="连续污染测点数")
    viewer.add_argument("--shift", type=float, default=15, help="给整个区间加上的数值")
    viewer.add_argument("--lag", type=int, default=12, help="最大整数滞后")
    viewer.add_argument("--pairs-at", type=int, help="仅输出指定滞后中跨越污染边界的点对")
    args = parser.parse_args()
    try:
        (run if args.command == "experiment" else inspect)(args)
    except (ValueError, OSError, OverflowError) as err:
        parser.exit(2, f"错误：{err}\n")


if __name__ == "__main__":
    main()
