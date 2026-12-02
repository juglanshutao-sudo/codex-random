"""Run or reanalyse the registered study from the command line."""
import argparse
import csv
import hashlib
import json
import shutil
import tempfile
from contextlib import contextmanager
import platform
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import scipy

from quadrature import D, EQUAL, SCHEMES, WEIGHTS, exact_iid_rmse, paired_intervals, rmse, sample_rows, variance_profile

ROOT = Path(__file__).resolve().parent
REGISTRATION = ROOT / "docs/preregistration.json"
CONFIG = json.loads(REGISTRATION.read_text())
FIELDS = ("replicate", "case", "m", "n", *SCHEMES)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_csv(path, rows, names):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=names)
        writer.writeheader()
        writer.writerows(rows)


def load_errors(path):
    grid = {("product", m) for m in CONFIG["powers"]}
    grid.update((case, CONFIG["primary_power"]) for case in ("equal", "additive"))
    repetitions = CONFIG["replicates"]
    errors = {key: np.full((repetitions, len(SCHEMES)), np.nan) for key in grid}
    with path.open(newline="") as f:
        reader = csv.DictReader(f, strict=True)
        if reader.fieldnames != list(FIELDS):
            raise ValueError(f"Raw CSV columns must be {list(FIELDS)}")
        for row in reader:
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"Expected {len(FIELDS)} fields at row {reader.line_num}")
            try:
                key = row["case"], int(row["m"])
                r = int(row["replicate"])
                n = int(row["n"])
                values = np.array([float(row[s]) for s in SCHEMES])
            except ValueError as exc:
                raise ValueError(f"Invalid number at row {reader.line_num}: {exc}") from exc
            if key not in grid or not 0 <= r < repetitions or n != 2**key[1]:
                raise ValueError(f"Unexpected design at row {reader.line_num}")
            if not np.isfinite(values).all() or np.isfinite(errors[key][r]).any():
                raise ValueError(f"Nonfinite or duplicated replicate at row {reader.line_num}")
            errors[key][r] = values
    if any(np.isnan(a).any() for a in errors.values()):
        raise ValueError("Missing replicate or design")
    equal = errors["equal", CONFIG["primary_power"]]
    if not np.array_equal(equal[:, 0], equal[:, 1]):
        raise ValueError("Equal-weight counterexample failed")
    return errors


def verdict(low, high, threshold):
    if high < threshold:
        return "support"
    if low > threshold:
        return "contradict"
    return "inconclusive"


def summarize(grouped):
    stats = []
    for (case, m), arr in sorted(grouped.items()):
        exact = exact_iid_rmse(EQUAL if case == "equal" else WEIGHTS, 2**m, additive=case == "additive")
        for i, scheme in enumerate(SCHEMES):
            x = arr[:, i]
            q = np.quantile(x, [.025, .5, .975])
            stats.append(dict(case=case, m=m, n=2**m, scheme=scheme,
                              rmse=float(rmse(x)), signed_q025=q[0], signed_median=q[1],
                              signed_q975=q[2], abs_q99=np.quantile(abs(x), .99),
                              max_abs=np.max(abs(x)), exact_iid_rmse=exact if scheme=="iid" else ""))
    m = CONFIG["primary_power"]
    primary = grouped["product", m]
    intervals = paired_intervals(primary, CONFIG["bootstrap_draws"], CONFIG["bootstrap_seed"],
                                 CONFIG["alpha_per_interval"])
    scores = rmse(primary)
    primary_results = {}
    for i, scheme in enumerate(SCHEMES[1:], start=1):
        low, high = intervals[i-1]
        threshold = CONFIG["upper_thresholds"][scheme]
        primary_results[scheme] = {"ratio":scores[0]/scores[i], "low":low, "high":high,
                                   "threshold":threshold, "decision":verdict(low, high, threshold)}
    return stats, primary_results


def draw(grouped, path):
    fig, (left, right) = plt.subplots(1, 2, figsize=(10.4, 4.2), layout="constrained")
    powers = CONFIG["powers"]
    sizes = [2**m for m in powers]
    colors = ["#196c72", "#c55729", "#4f578e"]
    labels = ["Early Sobol", "Reverse Sobol", "IID"]
    for i, (color, label) in enumerate(zip(colors, labels)):
        left.loglog(sizes, [rmse(grouped["product",m][:,i]) for m in powers],
                    marker=["o","^","s"][i], color=color, label=label)
        abs_errors = np.sort(abs(grouped["product",CONFIG["primary_power"]][:,i]))
        right.step(abs_errors, np.arange(1,len(abs_errors)+1)/len(abs_errors),
                   where="post", color=color, label=label)
    left.loglog(sizes, [exact_iid_rmse(WEIGHTS,n) for n in sizes], color="#373737",
                ls=":", label="Analytic IID")
    left.set(xticks=sizes, xticklabels=[str(n) for n in sizes], xlabel="Evaluations per estimate",
             ylabel="Root mean square error", title="Sample budget and accuracy")
    right.set(xscale="log", xlabel="Absolute integration error", ylabel="Fraction of scrambles",
              title="Error distribution at n = 1,024", ylim=(0,1.02))
    for ax in (left,right):
        ax.grid(alpha=.22)
    left.legend(fontsize=8)
    fig.savefig(path, dpi=150)
    plt.close(fig)


@contextmanager
def new_bundle(out):
    """Publish a complete set or leave the previous output untouched."""
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise ValueError(f"Choose a new or empty output directory: {out}")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        stage = Path(temp) / "bundle"
        stage.mkdir()
        yield stage
        stage.rename(out)


def runtime_versions():
    return {"numpy":np.__version__, "scipy":scipy.__version__, "matplotlib":matplotlib.__version__}


def validate_registration():
    if digest(REGISTRATION) != (ROOT/"docs/preregistration.sha256").read_text().split()[0]:
        raise ValueError("Registration digest mismatch")


def build_results(out, kind):
    raw = out / "trials.csv"
    grouped = load_errors(raw)
    stats, result = summarize(grouped)
    write_csv(out / "statistics.csv", stats, list(stats[0]))
    (out/"primary.json").write_text(json.dumps(result, indent=2) + "\n")
    draw(grouped, out / "accuracy.png")
    texts = {"support":"支持", "contradict":"与预期矛盾", "inconclusive":"证据不确定"}
    provenance = "冻结方案生成的原始试验" if kind == "generated" else "导入误差表的再分析，输入值由提供者给出"
    lines = ["# 重要输入的坐标顺序改变了多少误差？", "", provenance + "。", "",
             f"[本次分析输入](trials.csv) SHA-256 为 `{digest(raw)}`。", "",
             "主判据使用 256 组独立随机化，在每个方案恰好 1,024 次求值后与解析积分 1 比较。两个 Sobol 方案对同一组点调整权重映射，普通蒙特卡洛使用独立随机流。", "",
             "| 对照 | 早序 / 对照 RMSE | 配对 97.5% 区间 | 预设上界 | 分项结论 |",
             "|---|---:|---:|---:|---|"]
    for name, v in result.items():
        lines.append(f"| {name} | {v['ratio']:.4f} | [{v['low']:.4f}, {v['high']:.4f}] | {v['threshold']:.2f} | {texts[v['decision']]} |")
    decisions = {v["decision"] for v in result.values()}
    overall = "支持联合预测" if decisions == {"support"} else ("至少一项与预测矛盾" if "contradict" in decisions else "联合预测未得到明确支持")
    lines += ["", f"按冻结规则，{overall}。", "", "![误差随样本量的变化与主预算误差分布](accuracy.png)", "",
              "左图采用对数刻度。点为实测 RMSE，点线给出按独立同分布采样计算的理论 RMSE。右图给出绝对误差的经验累积分布。",
              "", "## 权重和相互作用", "", "| 机制，n=1,024 | 早序 RMSE | 倒序 RMSE | IID RMSE | 理论 IID RMSE |",
              "|---|---:|---:|---:|---:|"]
    for case in ("product","equal","additive"):
        a,b,c=rmse(grouped[case, CONFIG["primary_power"]])
        theory=exact_iid_rmse(EQUAL if case=="equal" else WEIGHTS, 1024, additive=case=="additive")
        lines.append(f"| {case} | {a:.6g} | {b:.6g} | {c:.6g} | {theory:.6g} |")
    lines += ["", "等权乘积保持主设计的权重平方和，倒序逐点保持原值。加法对照保留各坐标一阶项，删除交互项。两项均为描述性对照。",
              "", "六个预算共享每一组点的前缀，不能合并成更多独立重复。区间以整组为重抽样单位，分别采用 1.25% 和 98.75% 分位数。", "",
              "主结果仅回答这个乘积、方向数表、置换和预算下的问题。所有预算、三种方案的误差分位数及最坏观测见 [统计表](statistics.csv)。"]
    lines += ["", "## 解析有效维度", "",
              "令 bⱼ = aⱼ²/3。乘积展开中每个非空坐标子集 u 是正交项，方差为 ∏ⱼ∈ᵤ bⱼ。前 k 坐标解释的方差为 ∏ⱼ≤ₖ(1+bⱼ)−1；"
              "乘积 ∏ⱼ(1+bⱼz) 中 zʳ 的系数为 r 阶交互方差。下表对两种累积解释比例取首次达到 99% 的维度。", "",
              "| 赋权映射 | 截断维度 | 前四坐标解释比例 | 叠加维度 | 一阶解释比例 |", "|---|---:|---:|---:|---:|"]
    for name, weights in (("早序", WEIGHTS), ("倒序", WEIGHTS[::-1])):
        p = variance_profile(weights)
        lines.append(f"| {name} | {p['truncation']} | {p['prefix'][3]:.8f} | {p['superposition']} | {p['by_order'][0]:.6f} |")
    lines += ["", "倒序改变重要变量落在哪些坐标上，保留了每阶交互的方差。给定预算的误差还受到这些坐标的联合投影质量影响。"]
    (out / "report.md").write_text("\n".join(lines) + "\n")


    manifest = {"kind": kind, "python":platform.python_version(), "packages":runtime_versions(),
                "dimension":D, "registration_sha256":digest(REGISTRATION),
                "raw_sha256":digest(raw), "n_raw_rows":sum(len(rows) for rows in grouped.values()),
                "derived_sha256":{name:digest(out/name) for name in
                                  ("statistics.csv","primary.json","report.md","accuracy.png")}}
    if kind == "generated":
        manifest["scrambler"] = "SciPy LMS+digital shift; Joe-Kuo search criterion 6; 30 bits"
        manifest["stream_scheme"] = "SeedSequence([427104, replicate, 1 or 2]); net and IID use disjoint generators"
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


def report(raw, out):
    validate_registration()
    with new_bundle(out) as stage:
        shutil.copyfile(raw, stage/"trials.csv")
        build_results(stage, "reanalysis")


def run(out):
    installed = runtime_versions()
    if installed != CONFIG["pinned"]:
        raise ValueError(f"Install requirements.txt to reproduce the study. Found {installed}")
    validate_registration()
    with new_bundle(out) as stage:
        rows = (row for r in range(CONFIG["replicates"]) for row in
                sample_rows(CONFIG["seed"], r, CONFIG["powers"], CONFIG["primary_power"]))
        write_csv(stage/"trials.csv", rows, FIELDS)
        build_results(stage, "generated")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    full = subs.add_parser("run", help="Generate all registered trials, tables and figure")
    full.add_argument("--out", type=Path, required=True)
    analysis = subs.add_parser("report", help="Regenerate tables and figure from raw signed errors")
    analysis.add_argument("--raw", type=Path, required=True)
    analysis.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "run":
            run(args.out)
        else:
            report(args.raw, args.out)
    except (OSError, ValueError, csv.Error) as error:
        parser.exit(2, f"Study error: {error}\n")
    print(f"Report: {args.out/'report.md'}")


if __name__ == "__main__":
    main()
