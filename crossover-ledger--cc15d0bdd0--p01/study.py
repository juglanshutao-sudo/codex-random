"""Reproduce the registered synthetic study, results, and two-panel figure."""
import argparse
import csv
from dataclasses import replace
import gzip
import io
import math
from pathlib import Path

import numpy as np

from crossover import Design, estimates, period_means, summarize, write_trial

SIZES = (24, 96, 384)
DELTAS = (-4, -2, -1, 0, 1, 2, 4)
R = 10000
DEFAULT_SEED = 61202


def order_check(observed, se, expected):
    if abs(observed) <= 4*se:
        return "unresolved"
    return "agrees" if observed * expected > 0 else "opposite"


def csv_rows(path, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        w = csv.DictWriter(file, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main_grid(out, seed):
    summaries, boundary, raw = [], [], {}
    for n in SIZES:
        base = Design(ab=n//2, ba=n//2)
        # The same subjects and errors are reused for every delta at this N.
        means = period_means(base, R, np.random.SeedSequence([seed, n]))
        raw[n] = means
        for delta in DELTAS:
            d = replace(base, delta=delta)
            shifted = means + [0, delta/2, 0, -delta/2]
            row = summarize(shifted, d)
            row["h1_bias_check"] = "agrees" if all(
                abs(row[k+"_emp_bias"]-row[k+"_bias"]) <= 4*row[k+"_bias_mcse"]
                for k in ("paired", "first")) else "outside"
            row["h2_risk_order"] = order_check(
                row["mse_gap"], row["gap_mcse"], row["paired_mse"]-row["first_mse"])
            summaries.append(row)
            # Pre-declared D=2. Fixed-risk blend uses known, simulated variances.
            bound = 2.
            gain = row["first_variance"] - row["paired_variance"]
            w = gain / (gain + bound**2/4)
            val = estimates(shifted, d.ab, d.ba)
            blend = w*val["paired"] + (1-w)*val["first"]
            theory = row["paired_variance"] + (1-w)**2*gain + (w*delta/2)**2
            boundary.append(dict(n=n, delta=delta, assumed_bound=bound, paired_weight=w,
                                 blend_mse=theory, empirical_mse=np.mean((blend-d.effect)**2),
                                 paired_mse=row["paired_mse"], first_mse=row["first_mse"]))
    csv_rows(out/"grid.csv", summaries)
    csv_rows(out/"bound.csv", boundary)
    # Save four original sequence-period means for every repetition at delta zero.
    with (out/"period-means.csv.gz").open("wb") as binary:
        with gzip.GzipFile(fileobj=binary, mode="wb", filename="", mtime=0) as compressed:
            with io.TextIOWrapper(compressed, encoding="utf8", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(("N","rep","AB_1","AB_2","BA_1","BA_2"))
                for n, means in raw.items():
                    writer.writerows((n, i, *v) for i, v in enumerate(means, start=1))
    return summaries, raw


def sensitivity(out, seed):
    results = []
    for ab, ba, delta, s in ((72, 24, 0, seed), (24, 72, 0, seed),
                             (48, 48, -4, seed+1), (48, 48, 0, seed+2)):
        d = Design(ab=ab, ba=ba, delta=delta)
        result = summarize(period_means(d, R, s), d)
        result["seed"] = s
        results.append(result)
    csv_rows(out/"sensitivity.csv", results)


def draw_figure(out, rows, raw):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    figure, (risk, distribution) = plt.subplots(1, 2, figsize=(10.5, 4.5),
                                                constrained_layout=True)
    blue, orange = "#14597a", "#ab472d"
    # The displayed points are Monte Carlo risks. Lines are analytic.
    show = [row for row in rows if row["ab"] == 48]
    x = np.linspace(-4, 4, 401)
    risk.plot(x, 8/96+x*x/4, c=blue, label="Paired two-period contrast")
    risk.axhline(52/96, color=orange, label="First-period contrast")
    for name, col, marker in (("paired",blue,"o"),("first",orange,"s")):
        risk.scatter(DELTAS, [r[f"{name}_emp_mse"] for r in show],
                     s=34, color=col, edgecolor="white", linewidth=.7, zorder=3, marker=marker)
    crit = math.sqrt(176/96)
    risk.axvspan(-crit, crit, color=blue, alpha=.08)
    risk.set(xlabel="Differential carryover (score points)",
             ylabel="Mean squared error (points²)", title="When does using both periods help?")
    risk.legend(loc="upper center", frameon=False, fontsize=9)
    vals = estimates(raw[96]+[0, -2, 0, 2], 48, 48)
    left = min(vals["paired"].min(), vals["first"].min()) - .1
    right = max(vals["paired"].max(), vals["first"].max()) + .1
    for name, col, label in (("paired",blue,"Paired"),("first",orange,"First period")):
        v = np.sort(vals[name])
        distribution.step(np.r_[left, v, right], np.r_[0, np.arange(1,len(v)+1)/len(v), 1],
                          where="post", color=col, label=label)
    distribution.axvline(2, ls="--", color="#444", label="True direct effect")
    distribution.set(xlabel="Estimated B − A (score points)", ylabel="Cumulative probability",
                     title="Carryover of −4 hides a two-point gain", ylim=(0,1.02))
    distribution.legend(loc="lower right", frameon=False, fontsize=9)
    for ax in (risk, distribution):
        ax.spines[["top","right"]].set_visible(False)
        ax.grid(axis="y", linestyle=":", alpha=.35)
        ax.set_axisbelow(True)
    figure.suptitle("Device learning  /  48 AB + 48 BA participants", fontsize=15)
    figure.savefig(out/"comparison.png", dpi=160)
    plt.close(figure)


def run(out, seed):
    out.mkdir(exist_ok=True, parents=True)
    rows, raw = main_grid(out, seed)
    sensitivity(out, seed)
    draw_figure(out, rows, raw)
    write_trial(out/"example.csv", Design(ab=12, ba=12, delta=-4), seed)
    print(f"{len(rows)} grid cells, {R} trials per cell, seed {seed}")
    print("Bias within four MCSE:", sum(r["h1_bias_check"]=="agrees" for r in rows))
    for status in ("agrees", "unresolved", "opposite"):
        print("MSE order", status, sum(r["h2_risk_order"]==status for r in rows))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("results"))
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    args = parser.parse_args()
    run(args.output, args.seed)
