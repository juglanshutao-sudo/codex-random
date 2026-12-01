"""Post-review ablation. Change only whether the arrival history sets the rate."""
from fractions import Fraction
from statistics import mean

from packing import Reservations
from study import MIXES, ORDERS, interval, result_directory, run_case, scenario, table


def control_case(seed, mix, order):
    row = run_case(seed, mix, order)
    _, stream = scenario(seed, mix, order)
    control = Reservations(Fraction(1))
    small = large = 0
    for i, item in enumerate(stream, 1):
        control.place(item)
        small += item == 4
        large += item == 6
        if len(control.loads) != max(small, large):
            raise ValueError(f"fixed-rate certificate mismatch at step {i}")
    fixed = len(control.loads)
    row.update({
        "fixed_bins": fixed,
        "fixed_excess": fixed - row["offline"],
        "fixed_vs_best": 100 * (row["best_bins"] - fixed) / len(stream),
        "history_gain": 100 * (fixed - row["reserve_bins"]) / len(stream),
    })
    return row


def control_summary(rows):
    summary = []
    for mix in MIXES:
        for order in ORDERS:
            group = [r for r in rows if (r["p_large"], r["order"]) == (mix, order)]
            gains = [r["history_gain"] for r in group]
            lo, hi = interval(gains)
            summary.append({
                "p_large": mix, "order": order, "paired_seeds": len(group),
                "mean_history_vs_best": mean(r["delta_per_100"] for r in group),
                "mean_fixed_vs_best": mean(r["fixed_vs_best"] for r in group),
                "mean_history_gain": mean(gains), "ci_low": lo, "ci_high": hi,
                "history_fewer": sum(g > 0 for g in gains),
                "same": gains.count(0), "history_more": sum(g < 0 for g in gains),
            })
    return summary


def control_report(summary):
    lines = [
        "# 固定留位率对照", "",
        "本项是独立评审后增加的探索性分析。唯一实验干预是把历史估计的比例换成常数 1，让每件小货都等待大货。"
        "沿用 V1 的 32 个历史种子、4 种测试频率、两种到货顺序、同一箱容量、同一分配机制和同一精确离线最优。",
        "", "前两列效应分别用 Best Fit 箱数减去各自策略成本。第三列用固定策略箱数减历史策略箱数，"
        "直接衡量读取这一批历史产生的增量。正值代表省箱，所有效应单位均为箱/百件。",
        "", "|大件概率|顺序|历史策略对 Best Fit|固定策略对 Best Fit|历史增量与 95% 区间|历史省箱/平/多箱的种子数|",
        "|---|---|---:|---:|---:|---:|",
    ]
    for r in summary:
        lines.append("|{p_large}|{order}|{mean_history_vs_best:+.2f}|{mean_fixed_vs_best:+.2f}|"
                     "{mean_history_gain:+.2f} [{ci_low:+.2f}, {ci_high:+.2f}]|"
                     "{history_fewer}/{same}/{history_more}|".format(**r))
    lines.extend([
        "", "## 对原有结论的影响", "",
        "在大件率 1/2、小件先到时，固定策略本身就能获得预注册 H1 所观察到的量级。"
        "固定策略下每件小货都保留混装位置，极端顺序造成的优势主要来自能等到互补大件。"
        "一次 64 件历史抽样允许留位比例下调，因此会改变相对固定策略的成本。",
        "", "大件率降到 1/8 时，部分历史样本给出的留位率低于 1，减少了从未等到大件的孤箱。"
        "训练前缀始终采自大件率 1/2 的分布，历史与新批次独立；这里量到的是这种有限样本规则相对指定常数的平均成本差。"
        "它没有识别对未来频数的可泛化预测能力或相对最优固定比例的优势。",
        "", "每格仍以 32 个种子作配对百分位引导区间，方法与 V1 相同。两种到货顺序的历史增量逐种子相等，"
        "因为两种预留策略的末态成本只依赖货物频数。各自列出两行是为了对照 Best Fit 的次序敏感性；比对历史增量时每种频率只拥有 32 个独立种子。",
    ])
    return "\n".join(lines) + "\n"


def run_ablation(out):
    with result_directory(out) as staged:
        rows = [control_case(seed, mix, order) for seed in range(32)
                for mix in MIXES for order in ORDERS]
        summary = control_summary(rows)
        table(staged / "raw.csv", rows)
        table(staged / "summary.csv", summary)
        (staged / "report.md").write_text(control_report(summary), encoding="utf-8")
    return out
