"""Frozen paired experiment and deterministic result files."""
import csv
from contextlib import contextmanager
import hashlib
import math
import random
import statistics
import tempfile
from fractions import Fraction
from pathlib import Path

from packing import Frame, audit, replay, reserve_rate

MIXES = ("1/8", "1/4", "1/2", "3/4")
ORDERS = ("random", "small-first")


def seeded(tag):
    return random.Random("pattern-berth/v1/" + tag)


def scenario(seed, mix, order):
    prefix_rng = seeded(f"prefix/{seed}")
    history = [6 if prefix_rng.randrange(2) == 0 else 4 for _ in range(64)]
    prob = Fraction(mix)
    item_rng = seeded(f"items/{seed}/{mix}")
    stream = [6 if item_rng.randrange(prob.denominator) < prob.numerator else 4
              for _ in range(512)]
    stream.sort()
    if order == "random":
        seeded(f"order/{seed}/{mix}").shuffle(stream)
    return history, stream


def write_trace(file, frames):
    writer = csv.writer(file, lineterminator="\n")
    writer.writerow(Frame._fields)
    writer.writerows(frames)


def run_case(seed, mix, order):
    history, stream = scenario(seed, mix, order)
    frames = replay(history, stream)
    optimal = audit(history, stream, frames)
    last = frames[-1]
    return {
        "seed": seed, "p_large": mix, "order": order, "history_large": history.count(6),
        "rate": str(reserve_rate(history)), "small": stream.count(4), "large": stream.count(6),
        "order_sha256": hashlib.sha256(bytes(stream)).hexdigest(),
        "offline": optimal, "best_bins": last.best_count, "reserve_bins": last.reserve_count,
        "best_excess": last.best_count - optimal, "reserve_excess": last.reserve_count - optimal,
        "delta_per_100": 100 * (last.best_count - last.reserve_count) / len(stream),
    }


def quantile(sorted_values, p):
    pos = (len(sorted_values) - 1) * p
    lo, hi = math.floor(pos), math.ceil(pos)
    return sorted_values[lo] + (pos - lo) * (sorted_values[hi] - sorted_values[lo])


def interval(values):
    rng = random.Random(8417)
    means = sorted(sum(rng.choices(values, k=len(values))) / len(values) for _ in range(5000))
    return quantile(means, .025), quantile(means, .975)


def summarize(rows):
    result = []
    for mix in MIXES:
        for order in ORDERS:
            group = [row for row in rows if (row["p_large"], row["order"]) == (mix, order)]
            worst = min(group, key=lambda r: (r["delta_per_100"], r["seed"]))
            delta = [r["delta_per_100"] for r in group]
            lo, hi = interval(delta)
            result.append({
                "p_large": mix, "order": order, "seeds": len(group),
                "mean_delta": statistics.mean(delta), "ci_low": lo, "ci_high": hi,
                "mean_best_excess": statistics.mean(r["best_excess"] for r in group),
                "mean_reserve_excess": statistics.mean(r["reserve_excess"] for r in group),
                "worst_seed": worst["seed"], "worst_delta": worst["delta_per_100"],
            })
    return result


def verdict(lo, hi, threshold, direction):
    if direction == "above":
        if lo > threshold:
            return "获支持"
        if hi < threshold:
            return "与阈值预测相悖"
    else:
        if hi < threshold:
            return "获支持"
        if lo > threshold:
            return "与阈值预测相悖"
    return "区间触及门槛，未获支持"


def report(summary, worst):
    lines = [
        "# 前缀预留实验结果", "",
        "每格 32 个种子，每批 512 件。D 为每百件中 Best Fit 使用的箱数减预留策略使用的箱数。正值表示预留节省箱，负值表示预留多用箱。额外箱数以整批为单位，与该批离线最优比较。",
        "", "|大件概率|到达顺序|D 均值|均值 95% 区间|Best Fit 额外箱|预留额外箱|最差种子|最差 D|",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for r in summary:
        lines.append("|{p_large}|{order}|{mean_delta:.2f}|[{ci_low:.2f}, {ci_high:.2f}]|"
                     "{mean_best_excess:.2f}|{mean_reserve_excess:.2f}|{worst_seed}|{worst_delta:.2f}|".format(**r))
    lines.extend(["", "## 预注册判读", ""])
    for label, mix, order, t, direction in (
            ("H1", "1/2", "small-first", 5, "above"), ("H2", "1/8", "random", -5, "below")):
        r = next(row for row in summary if row["p_large"] == mix and row["order"] == order)
        word = "高于" if direction == "above" else "低于"
        decision = verdict(r["ci_low"], r["ci_high"], t, direction)
        lines.append(f"- {label}（{mix}，{order}）预测均值{word} {t}。"
                     f"配对区间 [{r['ci_low']:.2f}, {r['ci_high']:.2f}]，{decision}。")
    lines.extend(["", "## 个案与适用范围", "",
                  "逐格最差定义为 D 最小，相同时取最小种子。全表最小 D 的首个案例已逐件保存为 worst.csv。"
                  f"该批种子 {worst['seed']}，大件概率 {worst['p_large']}，次序 {worst['order']}，"
                  f"预留用了 {worst['reserve_bins']} 箱，Best Fit 用了 {worst['best_bins']} 箱，"
                  f"离线最优为 {worst['offline']} 箱。", "",
                  "同一批的预留成本完全由频数和历史训练比例决定。变更排列只会改变 Best Fit 的末态成本及双方逐件轨迹。"
                  "随机到达与小件集中到达代表两种实验条件，后者是极端压力测试。两个命题分别判读，其余比较仅作描述。"
                  "这里使用合成数据、两种尺寸、固定箱容量、固定历史窗口。生产物流的货物组合、尺寸和顺序需要单独测量。"])
    return "\n".join(lines) + "\n"


def table(path, rows):
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


@contextmanager
def result_directory(out):
    out = Path(out)
    if out.exists():
        raise ValueError(f"choose a new output directory; already exists: {out}")
    if not out.parent.is_dir():
        raise ValueError(f"output parent does not exist: {out.parent}")
    with tempfile.TemporaryDirectory(prefix=".berth-", dir=out.parent) as tmp:
        staged = Path(tmp) / "run"
        staged.mkdir()
        yield staged
        staged.rename(out)


def run_study(out):
    with result_directory(out) as staged:
        rows = [run_case(seed, mix, order) for seed in range(32) for mix in MIXES for order in ORDERS]
        summary = summarize(rows)
        worst = min(rows, key=lambda r: r["delta_per_100"])
        history, stream = scenario(worst["seed"], worst["p_large"], worst["order"])
        table(staged / "raw.csv", rows)
        table(staged / "summary.csv", summary)
        with (staged / "worst.csv").open("w", encoding="utf-8", newline="") as file:
            write_trace(file, replay(history, stream))
        (staged / "report.md").write_text(report(summary, worst), encoding="utf-8")
    return out
