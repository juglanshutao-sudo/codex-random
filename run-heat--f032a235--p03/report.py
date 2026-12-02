"""Recompute the RH1 decision from the complete seed-level CSV."""
import argparse
import csv
import random
from statistics import mean
from pathlib import Path

from engine import POLICIES
from replay import FAMILIES


def load_grid(path):
    with path.open(newline="", encoding="utf8") as f:
        rows = list(csv.DictReader(f))
    cells = {(r["family"], int(r["seed"]), r["policy"]): r for r in rows}
    expected = {(f, s, p) for f in FAMILIES for s in range(100, 120) for p in POLICIES}
    if len(rows) != len(expected) or set(cells) != expected:
        raise ValueError("RH1 requires three families, four policies, and seeds 100–119")
    for family in FAMILIES:
        for seed in range(100, 120):
            paired = [cells[family, seed, p] for p in POLICIES]
            for col in ("trace_sha256", "final_sha256", "events", "writes", "hits", "misses", "grant", "live"):
                if len({r[col] for r in paired}) != 1:
                    raise ValueError(f"unpaired {family}/{seed}/{col}")
            for r in paired:
                total = sum(int(r[k]) for k in ("online_flush", "online_write", "drain_flush", "drain_write", "canonical_write"))
                if int(r["events"]) != 50000 or int(r["online_read"]) > int(r["grant"]) or float(r["wa"]) != total / int(r["user_bytes"]):
                    raise ValueError(f"invalid accounting {family}/{seed}/{r['policy']}")
    return cells


def interval(values):
    rng = random.Random(502)
    boots = sorted(mean(rng.choices(values, k=len(values))) for _ in range(2000))
    return boots[49], boots[1949]


def render(cells):
    seeds = range(100, 120)
    print("# 主网格的配对结果\n")
    print("每族 20 个独立种子，每条轨迹 50,000 次操作，同一轨迹在四个策略下只变更选文件规则。")
    print("\n| 族 | 选择器 | 总写放大 | 负查 p95 | 负查平均探测 | 清尾输出占总输出 |")
    print("| --- | --- | ---: | ---: | ---: | ---: |")
    for family in FAMILIES:
        for policy in POLICIES:
            rows = [cells[family, s, policy] for s in seeds]
            wa, tail, avg = [mean(float(r[k]) for r in rows) for k in ("wa", "miss_p95", "miss_mean")]
            debt = mean((int(r["drain_flush"]) + int(r["drain_write"]) + int(r["canonical_write"]))
                        / (float(r["wa"]) * int(r["user_bytes"])) for r in rows)
            print(f"| {family} | {policy} | {wa:.3f} | {tail:.2f} | {avg:.3f} | {debt:.1%} |")
    print("\n## 预定判据\n")
    print("变化为每种子 heat/overlap − 1 的均值。括号给出种子配对重抽样 2,000 次的描述性 95% 区间。阈值应用于点估计。")
    print("\n| 族 | 指标 | 相对变化（区间） | 通过数／20 个单种子 | 门槛 | 均值判定 |")
    print("| --- | --- | ---: | ---: | ---: | --- |")
    passed = True
    adverse = []
    for family in FAMILIES:
        threshold = -.05 if family == "drift" else .05
        for metric in ("wa", "miss_p95"):
            ratios = []
            for seed in seeds:
                after = float(cells[family, seed, "heat"][metric])
                before = float(cells[family, seed, "overlap"][metric])
                if before == 0:
                    raise ValueError(f"undefined relative difference: {family}/{seed}/{metric}")
                ratios.append(after / before - 1)
            delta = mean(ratios)
            low, high = interval(ratios)
            ok = delta <= threshold
            passed = passed and ok
            count = sum(d <= threshold for d in ratios)
            flag = "通过" if ok else "未过"
            print(f"| {family} | {metric} | {delta:+.2%} ({low:+.2%}, {high:+.2%}) | {count} | ≤ {threshold:+.0%} | {flag} |")
            if not ok:
                worst = seeds[ratios.index(max(ratios))]
                base = cells[family, worst, "overlap"][metric]
                heat = cells[family, worst, "heat"][metric]
                adverse.append(f"- {family}，种子 {worst}，{metric} 从 {float(base):.4g} 变为 {float(heat):.4g}。")
    verdict = "在声明范围内获得支持" if passed else "假设被反驳"
    print(f"\n**{verdict}。** 热点族须同时改善 ≥5%，其余两族的两项恶化均须 ≤5%。")
    if adverse:
        print("\n下列为未通过指标中相对变化最大的单个种子，全部种子均可在 grid.csv 查到。\n")
        print("\n".join(adverse))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("grid", type=Path)
    args = parser.parse_args()
    try:
        render(load_grid(args.grid))
    except (ValueError, OSError, KeyError) as exc:
        parser.exit(2, f"invalid study: {exc}\n")
