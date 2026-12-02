"""Summarize paired JSONL files and optionally draw the measured outcomes."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
from statistics import mean, median


def load(path):
    groups = defaultdict(dict)
    with path.open() as stream:
        for line in stream:
            row = json.loads(line)
            key = tuple(row[k] for k in ("slots", "fan_in", "shape", "size", "width", "seed"))
            if row["method"] in groups[key]:
                raise ValueError(f"duplicate method for {key}")
            groups[key][row["method"]] = row
    data = defaultdict(list)
    for key, pair in groups.items():
        c, r = pair["chunk"], pair["replacement"]
        if c["sha256"] != r["sha256"]:
            raise ValueError(f"mismatched result for {key}")
        data[key[:-1]].append((c, r))
    return data


def interior(row):
    formation = row["formation"]
    return formation["lengths"][1:formation["drain_run"]]


def saved_bytes(c, r):
    def writes(row):
        return sum(p["traffic"]["written"] for p in row["passes"])
    return writes(c) - writes(r)


def interval(values):
    lo, hi = min(values), max(values)
    return str(lo) if lo == hi else f"{lo}…{hi}"


def summary(data):
    print("| M | K | 输入 | N | 块宽 | 输入数 | 分块段数 | 置换段数 | 置换完整内部段均长/M | 节省轮次的输入数 | 节省的合并写字节范围 |")
    print("|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for (m, k, shape, n, width), pairs in data.items():
        interior_lengths = [v for _, r in pairs for v in interior(r)]
        multiple = f"{mean(interior_lengths)/m:.3f}" if interior_lengths else "—"
        counts = [interval([len(p[i]["formation"]["lengths"]) for p in pairs]) for i in (0, 1)]
        savings = sum(len(c["passes"]) > len(r["passes"]) for c, r in pairs)
        writes = interval([saved_bytes(c, r) for c, r in pairs])
        w = str(width) if shape == "block-reverse" else "—"
        print(f"| {m} | {k} | {shape} | {n} | {w} | {len(pairs)} | {counts[0]} | {counts[1]} | {multiple} | {savings}/{len(pairs)} | {writes} |")


def plot(main, held, destination):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(10, 4.6), layout="constrained")
    sizes = [512, 513, 992, 1024, 1056]
    wins = [sum(len(c["passes"]) > len(r["passes"])
                for c, r in main[32, 4, "uniform", n, 32]) for n in sizes]
    axes[0].bar(list(map(str, sizes)), wins, color="#00746c")
    axes[0].set(ylim=(0, 8.8), yticks=range(0, 9, 2), xlabel="Input records",
                ylabel="Seeds with fewer merge passes (of 8)", title="Where does a longer run save a pass?")
    for i, n in enumerate(wins):
        axes[0].text(i, n + .12, str(n), ha="center")
    ks = [2, 4, 8, 16]
    values = [[saved_bytes(c, r) / 1024 for c, r in held[32, k, "uniform", 1056, 32]] for k in ks]
    for i, vals in enumerate(values):
        axes[1].plot([i, i], [min(vals), max(vals)], color="#186291", linewidth=2)
        axes[1].scatter(i, median(vals), color="#186291", zorder=3)
    axes[1].axhline(0, color="#555", linewidth=.8)
    axes[1].set(xticks=range(4), xticklabels=ks, xlabel="Merge fan-in",
                ylabel="Merge writes saved (KiB)", title="The same 1,056 records, different fan-ins")
    axes[1].text(.98, .93, "Median and full range\n8 held-out seeds", transform=axes[1].transAxes,
                 ha="right", va="top", fontsize=9)
    for ax in axes:
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", alpha=.15)
    fig.suptitle("Replacement selection versus fixed chunks · 32 record slots", fontsize=14)
    fig.savefig(destination, dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--figure", type=Path, help="optional PNG output (requires matplotlib)")
    args = parser.parse_args()
    primary = load(Path("evidence/primary.jsonl"))
    sensitivity = load(Path("evidence/sensitivity.jsonl"))
    print("# 固定预案与敏感性复验数据汇总\n\n每行比较配对输入。正字节差表示置换选择写得更少；内部段均值按段合并。\n\n## 预定实验\n")
    summary(primary)
    print("\n### 长均匀流的逐种子估计\n")
    print("每列均值以该种子中首段之后、首次无法补充输入之前的段为样本。段共享同一输入流。\n")
    print("| 种子 | 完整内部段数 | 平均长度/M |")
    print("|---:|---:|---:|")
    for _, row in primary[32, 4, "uniform", 8192, 32]:
        complete = interior(row)
        print(f"| {row['seed']} | {len(complete)} | {mean(complete)/row['slots']:.6f} |")
    print("\n## 扩展实验\n")
    summary(sensitivity)
    if args.figure:
        plot(primary, sensitivity, args.figure)
