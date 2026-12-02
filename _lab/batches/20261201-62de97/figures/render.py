"""Reproduce the batch study plate from the four project evidence directories."""
import csv
import json
from fractions import Fraction
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import findfont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
COLORS = ["#12665a", "#a74924", "#4568a3"]
INK = "#192d31"


def evidence(slot, filename):
    directory, = ROOT.glob(f"*--62de97--p{slot:02}")
    return directory / "evidence" / filename


def table(slot, filename):
    with evidence(slot, filename).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def data(slot, filename):
    return json.loads(evidence(slot, filename).read_text(encoding="utf-8"))


def base(axis, heading, detail, y_label):
    axis.set_title(heading, loc="left", fontsize=16, pad=29, color=INK)
    axis.text(0, 1.045, detail, transform=axis.transAxes, fontsize=10, color="#526466")
    axis.set_ylabel(y_label)
    axis.set_axisbelow(True)
    axis.grid(axis="y", color="#dee5e0", linewidth=.85)
    axis.spines[["top", "right"]].set_visible(False)
    axis.spines[["bottom", "left"]].set_color("#9ba9a7")
    axis.tick_params(length=3, color="#9ba9a7")


def packing(ax):
    rows = table(1, "budget-tradeoffs.csv")
    base(ax, "装箱时，多等几件能省多少箱？", "每条流 128 件，三组各 40 条；基线逐件装箱。", "平均节省箱数")
    for family, label, color, marker in zip(
        ["uniform", "complement", "drift"], ["均匀", "互补尺寸", "漂移"], COLORS, ["o", "s", "^"]
    ):
        selected = [row for row in rows if row["family"] == family]
        ax.plot(range(len(selected)), [float(r["mean_saved"]) for r in selected],
                linewidth=2, marker=marker, color=color, label=label, markersize=5)
    labels = [f"{r['batch']}\n{float(r['median_delay']):g}" for r in selected]
    ax.set_xticks(range(len(selected)), labels)
    ax.set_xlabel("批量（上行）／等待的到达件数中位数（下行）")
    ax.legend(frameon=False, loc="upper left")


def waiting(ax):
    base(ax, "旧时刻表何时抵消整形收益？", "总周期与班数固定，班距由 2、8、2、8 分钟调至等距。", "平均等待变化（分钟）")
    ax.axhline(0, color=INK, lw=.9)
    for filename, label, color in zip(["mixed.csv", "mixed-updated.csv"],
                                      ["无人按新表到站", "半数按新表到站"], COLORS):
        rows = table(2, filename)
        x = [100 * float(Fraction(r["stale"])) for r in rows]
        y = [float(Fraction(r["delta_mean"])) for r in rows]
        neutral = 100 * float(Fraction(rows[0]["break_even_stale_share"]))
        ax.plot(x, y, marker=".", color=color, lw=2, label=label)
        ax.scatter([neutral], [0], color=color, edgecolor="white", zorder=4, s=65)
        ax.annotate(f"{neutral:g}%", (neutral, 0), xytext=(0, 8 if filename=="mixed.csv" else -17),
                    textcoords="offset points", ha="center", color=color)
    ax.set_xlabel("仍按旧表到站的人口比例（%）")
    ax.legend(frameon=False, loc="upper left")


def tuning(ax):
    d = data(3, "sweep.json")
    x, y = [], []
    for run in d["runs"]:
        method, = (row for row in run["methods"] if row["method"] == "comma_constrained")
        x.append(run["edo"])
        y.append(method["max_weighted_microcents"] / 1_000_000)
    rises = [i for i in range(1, len(y)) if y[i]>y[i-1]]
    base(ax, "八度等分更多，音程误差还会反弹", "固定 12 个目标音程，要求 81/80 映射到零步。", "最坏误差（音分，对数刻度）")
    ax.plot(x, y, color=COLORS[0], lw=1.5)
    ax.scatter([x[i] for i in rises], [y[i] for i in rises], color=COLORS[1], s=15,
               label=f"相对前一个等分数上升（{len(rises)} 次）", zorder=3)
    ax.set_yscale("log")
    ax.set_xticks([1,12,24,36,48,60,72])
    ax.set_xlabel("每八度等分数")
    ax.legend(frameon=False, loc="upper right")


def matching(ax):
    ranked = data(4, "rank-gap-summary.json")
    summary = data(4, "summary.json")
    families = ["uniform", "hotspot", "scarcity"]
    base(ax, "覆盖增加后，首选仍有改进空间", "每组 40 张偏好图 × 16 个优先顺序，每根柱为组均值。", "每次分配的人数差")
    cover = [summary[f]["mean_more_matched"] for f in families]
    priority = [ranked[f]["heuristic_gap"]/ranked[f]["orders"] for f in families]
    for offset, values, color, label in [(-.18,cover,COLORS[0],"增广比串行多获配"),
                                          (.18,priority,COLORS[1],"同覆盖下可多获首选")]:
        bars = ax.bar([i+offset for i in range(3)],values,width=.34,color=color,label=label)
        ax.bar_label(bars,fmt="%.2f",padding=3,fontsize=9)
    ax.set_ylim(0,max(cover+priority)*1.47)
    ax.set_xticks(range(3), ["均匀偏好", "热点偏好", "稀缺席位"])
    ax.set_xlabel("合成偏好分布")
    ax.legend(frameon=False, ncol=2, loc="upper center", fontsize=9.5)


def main():
    family = "Noto Sans CJK JP"
    findfont(family, fallback_to_default=False)
    plt.rcParams.update({"font.family": family, "font.size":11, "axes.labelcolor":INK,
                         "xtick.color":INK, "ytick.color":INK,"axes.unicode_minus":False})
    fig, axes = plt.subplots(2, 2, figsize=(14,9.3))
    fig.patch.set_facecolor("#fafbf7")
    for axis in axes.flat:
        axis.set_facecolor("#fafbf7")
    fig.subplots_adjust(left=.085, right=.97, top=.825, bottom=.095, hspace=.61, wspace=.28)
    fig.text(.055,.945,"四项探索实验",fontsize=25,color=INK)
    fig.text(.056,.905,"装箱、候车、音律与志愿分配 · 批次 20261201-62de97",fontsize=12,color="#526466")
    for draw, axis in zip([packing, waiting, tuning, matching],axes.flat):
        draw(axis)
    fig.savefig(HERE/"research-results.png", dpi=145)
    plt.close(fig)


if __name__ == "__main__":
    main()
