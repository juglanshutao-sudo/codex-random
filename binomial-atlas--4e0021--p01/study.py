"""Publish data for the frozen study into a new directory."""
import csv
import gzip
import io
import json
import os
from pathlib import Path
import tempfile

import numpy as np

from atlas import METHODS, audit, evaluate, event_table, intervals


SIZES = (5, 10, 20, 40, 80, 160)
LEVELS = (.90, .95, .99)
DOMAINS = (("full", 0., 1.), ("interior", .05, .95))


def write_csv(path, rows):
    def write(stream):
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    if path.suffix == ".gz":
        with path.open("wb") as raw, gzip.GzipFile(filename="", fileobj=raw, mode="wb",
                                                   mtime=0, compresslevel=6) as compressed:
            with io.TextIOWrapper(compressed, encoding="utf-8", newline="") as stream:
                write(stream)
    else:
        with path.open("w", encoding="utf-8", newline="") as stream:
            write(stream)


def draw(path, comparisons, premiums):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, (coverage, width) = plt.subplots(1, 2, figsize=(10.5, 4.4), layout="constrained")
    fig.suptitle("How much error does a coverage grid hide?", fontsize=18)
    x = np.arange(len(SIZES))
    for key, label, color, marker in [
        ("optimism_100", "Step 0.01", "#94431a", "o"),
        ("optimism_1000", "Step 0.001", "#005f73", "s"),
    ]:
        y = [100*r[key] for r in comparisons]
        coverage.plot(x, y, marker=marker, label=label, color=color, linewidth=1.6)
    coverage.set_title("Wilson, 95% confidence, p in [0.05, 0.95]")
    coverage.set_ylabel("Grid minimum minus infimum (percentage points)")
    coverage.legend(frameon=False)
    width.plot(np.arange(2,6), [100*r["premium"] for r in premiums],
               marker="D", color="#3c5d35", linewidth=1.6)
    width.set_title("Clopper–Pearson minus Wilson, 95% confidence")
    width.set_ylabel("Uniform-p mean width premium (percentage points)")
    for ax in (coverage, width):
        ax.set_xticks(x, SIZES)
        ax.set_xlabel("Number of trials")
        ax.spines[["top","right"]].set_visible(False)
        ax.grid(axis="y", alpha=.2)
        ax.set_ylim(bottom=0)
    fig.savefig(path, dpi=150, metadata={"Software":"Binomial Coverage Atlas V1"})
    plt.close(fig)


def run_study(folder):
    summaries, event_rows, interval_rows, samples = [], [], [], []
    grid = np.arange(1001)/1000
    for level in LEVELS:
        for n in SIZES:
            for method in METHODS:
                context = dict(confidence=level, n=n, method=method)
                bounds = intervals(n, level, method)
                interval_rows.extend(dict(**context, count=x, lower=lo, upper=hi)
                                     for x,(lo,hi) in enumerate(bounds))
                coverage, length = evaluate(bounds, grid)
                samples.extend(dict(**context, p=p, coverage=c, expected_length=w)
                               for p,c,w in zip(grid,coverage,length))
                for name, low, high in DOMAINS:
                    case = dict(**context, domain=name, lower=low, upper=high)
                    events = event_table(bounds, low, high)
                    row = dict(**case, **audit(bounds, low, high, events))
                    for denominator in (100,1000):
                        indices = np.arange(0,1001,1000//denominator)
                        indices = indices[(grid[indices]>=low) & (grid[indices]<=high)]
                        j = indices[np.argmin(coverage[indices])]
                        row[f"grid_min_{denominator}"] = coverage[j]
                        row[f"grid_argmin_{denominator}"] = grid[j]
                        row[f"optimism_{denominator}"] = coverage[j]-row["infimum"]
                    summaries.append(row)
                    event_rows.extend(dict(**case, **event) for event in events)
    primary = [r for r in summaries if r["domain"] == "interior" and
               r["confidence"] == .95 and r["method"] == "wilson"]
    premiums = []
    for n in SIZES[2:]:
        widths = {r["method"]:r["uniform_p_mean_length"] for r in summaries
                  if r["n"] == n and r["confidence"] == .95 and r["domain"] == "full"}
        premiums.append(dict(n=n, clopper_pearson=widths["clopper-pearson"],
                             wilson=widths["wilson"], premium=widths["clopper-pearson"]-widths["wilson"]))
    h1 = [r["n"] for r in primary if r["optimism_100"]>=.01]
    h2 = [r["n"] for r in primary if r["optimism_1000"]>.0025]
    series = [r["premium"] for r in premiums]
    h3 = all(x>0 for x in series) and all(x>y for x,y in zip(series, series[1:]))
    decisions = {
        "H1":{"supported":len(h1)>=3,"n_meeting_threshold":h1,"required_count":3,
              "threshold_probability":.01},
        "H2":{"supported":not h2,"n_exceeding_threshold":h2,"threshold_probability":.0025},
        "H3":{"supported":h3,"uniform_p_mean_width":premiums},
    }
    write_csv(folder/"summary.csv", summaries)
    write_csv(folder/"intervals.csv.gz", interval_rows)
    write_csv(folder/"events.csv.gz", event_rows)
    write_csv(folder/"grid.csv.gz", samples)
    (folder/"decisions.json").write_text(json.dumps(decisions,indent=2,allow_nan=False)+"\n")
    draw(folder/"comparison.png", primary, premiums)


def publish(output):
    output = Path(output)
    if output.exists():
        raise ValueError(f"output exists: {output}. Choose a new directory")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent, prefix=".binomial-") as temp:
        folder = Path(temp)/"study"
        folder.mkdir()
        run_study(folder)
        os.rename(folder, output)
