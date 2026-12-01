"""Render the V1 comparison plate directly from the four published datasets.

Requires matplotlib and Noto Sans CJK (set FIGURE_FONT to another CJK font file).
"""
import csv
import os
from fractions import Fraction
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.ticker import PercentFormatter

BATCH = Path(__file__).resolve().parent
ROOT = BATCH.parents[2]
font = os.environ.get("FIGURE_FONT", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
font_manager.fontManager.addfont(font)
plt.rcParams.update({"font.family": font_manager.FontProperties(fname=font).get_name(),
                     "axes.unicode_minus": False, "font.size": 10, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.axisbelow": True})
TEAL, RUST, INK = "#117569", "#ad4d2a", "#343d49"


def rows(slot, filename):
    project, = ROOT.glob("*--8fd9--" + slot)
    with (project / filename).open() as stream:
        return list(csv.DictReader(stream))


def title(ax, heading, ylabel):
    ax.set_title(heading, loc="left", weight="bold", fontsize=13, pad=10)
    ax.set_ylabel(ylabel)
    ax.grid(axis="y", color="#dadee1", linewidth=.65)


def main():
    fig, axes = plt.subplots(2, 2, figsize=(12.8, 8.3), layout="constrained")
    ax = axes[0, 0]
    data = rows("p01", "evidence/summary.csv")
    conditions = [("uniform", "连续编号"), ("gap_41_80", "缺少 41–80"), ("first_60_visible", "只可抽到前 60 号")]
    for i, (key, label) in enumerate(conditions):
        row, = [r for r in data if r["scenario"] == key and r["k"] == "8" and r["truth"] == "endpoint"]
        value = float(row["exact_coverage"]) * 100
        ax.bar(i, value, color=[TEAL, INK, RUST][i], width=.6)
        ax.text(i, value + 2, f"{value:.1f}%", ha="center", fontsize=10)
    ax.axhline(95, color=RUST, linestyle=":", linewidth=1)
    ax.set(xticks=range(3), xticklabels=[c[1] for c in conditions], ylim=(0, 108))
    ax.yaxis.set_major_formatter(PercentFormatter(100))
    title(ax, "编号尽头　|　名义 95% 区间能否覆盖末号 100？", "精确覆盖率（抽 8 张）")

    ax = axes[0, 1]
    data = [r for r in rows("p02", "evidence/study/summary.csv")
            if r["width"] == "64" and int(r["n"]) > 0]
    for key, label, color in [("raw_rrmse", "原始 HLL", RUST), ("small_rrmse", "含小基数修正", TEAL)]:
        ax.plot([int(r["n"]) for r in data], [100 * float(r[key]) for r in data],
                marker=".", color=color, label=label)
    ax.set(xscale="log", yscale="log", xlabel="流中不同元素数量（对数刻度）")
    ax.legend(frameon=False)
    title(ax, "寄存器普查　|　小基数修正在何处有效？", "相对均方根误差（%，对数刻度）")

    ax = axes[1, 0]
    data = [r for r in rows("p03", "evidence/study/metrics.csv") if r["case"].startswith("bundle-")]
    for resistance, color in zip([0, 1, 4, 20], [RUST, "#b18a4c", INK, TEAL]):
        group = sorted((r for r in data if int(r["shared_ohm"]) == resistance), key=lambda r: int(r["arms"]))
        ax.plot([int(r["arms"]) for r in group], [100 * float(Fraction(r["relative_bias"])) for r in group],
                "o-", ms=3, color=color, label=f"共享 {resistance} Ω")
    ax.set(xlabel="每条为 4 Ω 的并联支路数", xticks=[1, 2, 4, 8, 12])
    ax.legend(frameon=False, ncols=2, fontsize=9)
    title(ax, "并路电阻簿　|　只取最短一条路会高估多少？", "相对高估（%）")

    ax = axes[1, 1]
    data = rows("p04", "results/benchmark.csv")
    for family, label, color in [("even", "偶重根", RUST), ("pair", "近邻单根对", TEAL)]:
        points = []
        for cells in [8, 32, 128]:
            group = [r for r in data if r["family"] == family and int(r["cells"]) == cells]
            points.append(100 * sum(int(r["missed"]) for r in group) / sum(int(r["expected"]) for r in group))
        ax.plot(["8", "32", "128"], points, "o-", ms=4, color=color, label=label)
    ax.set(xlabel="均匀变号扫描的格数", ylim=(-6, 108))
    ax.yaxis.set_major_formatter(PercentFormatter(100))
    ax.legend(frameon=False)
    title(ax, "重根清点　|　加密网格能找回哪些根？", "未找回的不同实根比例")
    fig.savefig(BATCH / "study-plate.png", dpi=155, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
