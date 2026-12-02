"""Reproduce the prespecified grid and null-size extrema."""
import argparse
import csv
import json
from fractions import Fraction as F
from pathlib import Path
from mcnemar import rates


def run(out, plot=False):
    out.mkdir(parents=True, exist_ok=True)
    records, summary = [], []
    for alpha in map(F, (".01", ".05", ".1")):
        null = []
        for d in range(61):
            for q in map(F, (".2", ".35", ".5", ".65", ".8")):
                r = rates(d, alpha, q)
                a, b = r["exact"], r["mid"]
                records.append(dict(d=d, alpha=float(alpha), q=float(q),
                    exact_accept_b="..".join(map(str, a["accept_b"])),
                    mid_accept_b="..".join(map(str, b["accept_b"])),
                    exact_rate=a["rate"], mid_rate=b["rate"],
                    exact_fraction=a["fraction"], mid_fraction=b["fraction"]))
                if q == F(1,2):
                    null.append((d, F(a["fraction"]), F(b["fraction"])))
        d_peak, exact, mid = max(null, key=lambda x:x[2])
        summary.append(dict(alpha=float(alpha), peak_d=d_peak, peak_mid=str(mid),
            excess=float(mid-alpha), exact_at_peak=str(exact),
            exceeding_d=[d for d, _, m in null if m > alpha]))
    with (out/"grid.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=records[0])
        writer.writeheader()
        writer.writerows(records)
    (out/"extrema.json").write_text(json.dumps(summary, indent=2)+"\n")
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        from matplotlib import pyplot as plt
        fig, axes = plt.subplots(2, 1, figsize=(9, 7), sharex=True, layout="constrained")
        for ax, q, title in zip(axes, [.5,.8], ["Null direction probability 0.50",
                                                 "Alternative direction probability 0.80"]):
            selected = [r for r in records if r["alpha"] == .05 and r["q"] == q]
            for label, color, style in (("exact","#0c5875","-"),("mid","#b13c21","--")):
                ax.plot([r["d"] for r in selected], [r[label+"_rate"] for r in selected],
                        style, marker=".", color=color, label=label, linewidth=1.4)
            ax.set(title=title, ylabel="Conditional rejection probability", xlim=(0,60))
            ax.grid(axis="y", alpha=.2)
        axes[0].axhline(.05, color="#252525", linestyle=":", label="Nominal 0.05")
        axes[0].legend(loc="lower right", ncols=3)
        axes[1].set_xlabel("Number of discordant pairs (d)")
        fig.suptitle("How many pairs switched direction?", fontsize=16)
        fig.savefig(out/"conditional-rates.png", dpi=130)
        plt.close(fig)
    print("grid rows:", len(records), "extrema:", [(r["peak_d"],r["excess"]) for r in summary])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=Path("demo"))
    p.add_argument("--plot", action="store_true", help="requires Matplotlib")
    args = p.parse_args()
    run(args.out, args.plot)
