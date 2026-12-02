"""Fresh-scramble follow-up to the frozen primary study."""
import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from quadrature import D, WEIGHTS, designs, evaluate, rmse, variance_profile
from study import CONFIG, ROOT, digest, new_bundle, runtime_versions, write_csv

PROTOCOL = ROOT / "docs/permutation-protocol.json"
DESIGN = json.loads(PROTOCOL.read_text())


def assignments():
    rank = np.arange(D)
    return {"early":rank, "swap_adjacent":rank.reshape(-1, 2)[:, ::-1].ravel(),
            "rotate_right_8":np.roll(rank,8), "reverse":rank[::-1]}


def run(out):
    if runtime_versions() != CONFIG["pinned"]:
        raise ValueError("Install requirements.txt before reproducing this diagnostic")
    ranks = assignments()
    if list(ranks) != DESIGN["mappings"]:
        raise ValueError("Mapping order conflicts with protocol")
    n = 2**DESIGN["power"]
    reps = DESIGN["replicates"]
    with new_bundle(out) as stage:
        errors = np.empty((reps, len(ranks)))
        trials = []
        for rep in range(reps):
            net, _ = designs(DESIGN["seed"], rep, DESIGN["power"])
            for col, (name, indices) in enumerate(ranks.items()):
                errors[rep, col] = evaluate(net, WEIGHTS[indices]).mean()-1
                trials.append(dict(replicate=rep, mapping=name, n=n, signed_error=errors[rep,col]))
        write_csv(stage/"trials.csv",trials,list(trials[0]))
        summaries, profiles = [], []
        fig, (ax, ecdf) = plt.subplots(1,2,figsize=(10,4),layout="constrained")
        for col, (name, indices) in enumerate(ranks.items()):
            profile = variance_profile(WEIGHTS[indices], DESIGN["dimension_fraction"])
            for j, (prefix, order) in enumerate(zip(profile["prefix"],profile["by_order"])):
                profiles.append(dict(mapping=name, k=j+1, rank_at_column=int(indices[j])+1,
                                     prefix_variance_fraction=prefix, order_variance_fraction=order))
            e = errors[:,col]
            squares = e**2
            summaries.append(dict(mapping=name, replicates=reps, n=n, rmse=float(rmse(e)),
                                  rmse_relative_to_early=float(rmse(e)/rmse(errors[:,0])),
                                  abs_q95=float(np.quantile(abs(e),.95)),
                                  largest_squared_error_share=float(squares.max()/squares.sum()),
                                  truncation_99=profile["truncation"],
                                  superposition_99=profile["superposition"]))
            label = name.replace("_"," ")
            ax.plot(range(1,D+1),profile["prefix"],label=label)
            ecdf.step(np.sort(abs(e)),np.arange(1,reps+1)/reps,where="post",label=label)
        ax.axhline(.99,ls=":",color="gray")
        ax.set(xlabel="Prefix length", ylabel="Fraction of total variance", title="Analytic variance concentration")
        ecdf.set(xscale="log", xlabel="Absolute error", ylabel="Fraction of scrambles", title=f"Paired estimates at n = {n:,}")
        for axis in (ax,ecdf):
            axis.grid(alpha=.2)
        ax.legend(fontsize=8)
        fig.savefig(stage/"permutations.png",dpi=150)
        plt.close(fig)
        write_csv(stage/"profiles.csv",profiles,list(profiles[0]))
        write_csv(stage/"statistics.csv",summaries,list(summaries[0]))
        lines = ["# 四种坐标映射的追加试验", "",
                 f"独立于原试验的 {reps} 组随机化使用种子 {DESIGN['seed']}。每组四种映射共享同一完整的 {n:,} 点网，各自接受相同求值预算。"
                 "早序给最大权重分配第一坐标；相邻交换逐对交换坐标；右移八位把最大的权重移到第九坐标。", "",
                 "| 映射 | 99% 截断维度 | 99% 叠加维度 | RMSE | 相对早序 | 绝对误差 95 分位 | 最大一组占总平方误差 |",
                 "|---|---:|---:|---:|---:|---:|---:|"]
        for s in summaries:
            lines.append("| {mapping} | {truncation_99} | {superposition_99} | {rmse:.6g} | {rmse_relative_to_early:.3f} | {abs_q95:.6g} | {largest_squared_error_share:.2%} |".format(**s))
        lines += ["", "![截断维度与绝对误差分布](permutations.png)", "",
                  f"相邻交换与早序的 99% 截断维度都是 {summaries[0]['truncation_99']}，相邻交换的 RMSE 为早序的 {summaries[1]['rmse_relative_to_early']:.3f} 倍。"
                  "截断维度概括了方差集中的位置，不能单独确定具体维对的有限样本表现。四种映射的叠加维度均相同。", "",
                  "表中比值只描述本批随机化。最大一组占比用最大单组平方误差除以全部组的平方误差总和，可以据此判断某个样本是否左右了均方误差。", "",
                  "[全部逐组误差](trials.csv) · [坐标赋权与解析方差](profiles.csv) · [汇总](statistics.csv)"]
        (stage/"report.md").write_text("\n".join(lines)+"\n")
        files = {p.name:digest(p) for p in sorted(stage.iterdir())}
        manifest = {"kind":"post-primary descriptive follow-up", "design":DESIGN,
                    "protocol_sha256":digest(PROTOCOL), "packages":runtime_versions(), "sha256":files}
        (stage/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    args = parser.parse_args()
    try:
        run(args.out)
    except (OSError,ValueError) as exc:
        parser.exit(2,f"Study error: {exc}\n")
    print(f"Report: {args.out/'report.md'}")
