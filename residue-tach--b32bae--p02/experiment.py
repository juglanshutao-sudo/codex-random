"""Reproduce paired Monte Carlo results and the two-panel experiment figure."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path

import numpy as np

from tach import TAU, fit, nearest_arc

KAPPAS = [0, 1, 4, 12, 40, 120]
SCHEDULES = [4, 2, 3]
N = 320


def simulate():
    rng = np.random.default_rng(20261202)
    truth = rng.uniform(-.5, .5, N)
    phases = rng.random(N)
    rows = []
    for kappa in KAPPAS:
        noise = rng.vonmises(0, kappa, size=(N, 3))/TAU
        choices = rng.random(N)
        for i, (speed, phase) in enumerate(zip(truth, phases)):
            for middle in SCHEDULES:
                times = [0, middle, 8]
                angles = (phase + speed*np.array(times) + noise[i]) % 1
                case = dict(times=times, angles=angles.tolist(), kappa=kappa, window=[-.5, .5])
                answer = fit(case)
                best = answer["best_speeds"]
                if best:
                    estimate = best[int(choices[i] * len(best))]
                elif kappa == 0:
                    estimate = choices[i]-.5
                else:
                    raise RuntimeError("A full period window must attain its maximum")
                baseline = nearest_arc(times, angles, -.5, .5)
                rows.append(dict(kappa=kappa, schedule=f"{middle}+{8-middle}", trial=i,
                                 speed=speed, phase=phase, angle0=angles[0], angle1=angles[1],
                                 angle2=angles[2], choice_u=choices[i], forced=estimate,
                                 baseline=baseline, best_count=len(best) if kappa else "continuum",
                                 rejected=int(answer["status"] != "unique_peak"),
                                 forced_wrong=int(abs(estimate-speed) >= 1/16),
                                 baseline_wrong=int(abs(baseline-speed) >= 1/16)))
    return rows


def summarize(rows):
    summaries = []
    for kappa in KAPPAS:
        for middle in SCHEDULES:
            schedule = f"{middle}+{8-middle}"
            group = [r for r in rows if r["kappa"] == kappa and r["schedule"] == schedule]
            chosen = [r for r in group if not r["rejected"]]
            summaries.append(dict(kappa=kappa, schedule=schedule, trials=len(group),
                forced_wrong=np.mean([r["forced_wrong"] for r in group]),
                baseline_wrong=np.mean([r["baseline_wrong"] for r in group]),
                rejected=1-len(chosen)/len(group), decided=len(chosen),
                decided_wrong=np.mean([r["forced_wrong"] for r in chosen]) if chosen else None,
                decided_mae=np.mean([abs(r["forced"]-r["speed"]) for r in chosen]) if chosen else None))
    return summaries


def paired_test(rows):
    groups = [[r["forced_wrong"] for r in rows if r["kappa"] == 12 and r["schedule"] == s]
              for s in ["4+4", "3+5"]]
    diff = np.subtract(*groups)
    rng = np.random.default_rng(731)
    boot = rng.choice(diff, size=(4000, N), replace=True).mean(axis=1)
    return dict(contrast="4+4 minus 3+5 forced wrong fraction, kappa=12", pair_count=N,
                observed=float(np.mean(diff)), percentile95=np.quantile(boot, [.025,.975]).tolist())


def figure(summary, output):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter

    fig, axes = plt.subplots(1, 2, figsize=(10.6, 4.4), layout="constrained")
    palette = ["#8e3d35", "#956520", "#126677"]
    x = range(len(KAPPAS))
    for middle, color in zip(SCHEDULES, palette):
        label = f"{middle}+{8-middle}"
        group = [r for r in summary if r["schedule"] == label]
        axes[0].plot(x, [r["forced_wrong"] for r in group], marker="o", color=color, label=label)
        axes[0].plot(x, [r["baseline_wrong"] for r in group], linestyle=":", color=color)
        # Offset overlapping symbols to reveal schedules with identical rejection rates.
        offset = {4:-.07, 2:0, 3:.07}[middle]
        axes[1].plot(np.arange(len(KAPPAS))+offset, [r["rejected"] for r in group],
                     marker={4:"s",2:"x",3:"o"}[middle], markerfacecolor="none", color=color,
                     label=label)
    for ax, title in zip(axes, ["A   Forced decisions", "B   Tie-aware decisions"]):
        ax.set_title(title, loc="left", weight="bold")
        ax.set_xlabel("Angular-noise concentration κ")
        ax.set_xticks(list(x), list(map(str,KAPPAS)))
        ax.set_ylim(-.05,1.06)
        ax.yaxis.set_major_formatter(PercentFormatter(1))
        ax.grid(axis="y", color=".88")
        ax.spines[["top","right"]].set_visible(False)
    axes[0].set_ylabel("Wrong total winding")
    axes[1].set_ylabel("Abstention rate")
    axes[0].legend(ncol=3, loc="lower left", title="Timing (ticks)", frameon=False)
    axes[1].legend(loc="center right", frameon=False)
    fig.suptitle("Three readings across eight ticks", x=.053, ha="left", weight="bold", fontsize=16)
    fig.supxlabel("Solid: circular fit.   Dotted: nearest-arc baseline.   320 paired trials per concentration.",
                  fontsize=10, ha="center")
    fig.savefig(output, dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("evidence"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    rows = simulate()
    data = io.StringIO()
    writer = csv.DictWriter(data, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    (args.out / "trials.csv.gz").write_bytes(gzip.compress(data.getvalue().encode(), mtime=0))
    report = summarize(rows)
    with (args.out / "rates.csv").open("w", newline="", encoding="utf-8") as target:
        writer = csv.DictWriter(target, fieldnames=list(report[0]))
        writer.writeheader()
        writer.writerows(report)
    test = paired_test(rows)
    (args.out / "contrast.json").write_text(json.dumps(test, indent=2)+"\n")
    figure(report, args.out / "rates.png")
    print(json.dumps(test))


if __name__ == "__main__":
    main()
