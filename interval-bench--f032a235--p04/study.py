"""Run the fixed simulation design and produce raw counts and recalculable summaries."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
from scipy.special import expit, logit
from scipy.stats import beta

from intervals import beta_difference, evaluate, posterior

METHODS = ("borrow", "newcombe", "jeffreys", "agresti_caffo", "pooled")
FORMS = ("same", "spread", "reversal")
N_TEST = 20000
BLOCK = 100


def scenarios(training=False):
    ns = [16, 48] if training else [10, 25, 80]
    backgrounds = [.08, .35] if training else [.02, .20, .50]
    for n in ns:
        for b in backgrounds:
            for form in FORMS[:2] if training else FORMS:
                base = np.full(6, logit(b))
                effect = np.full(6, .55)
                if form == "spread":
                    base += [-.65, -.35, -.15, .15, .35, .65]
                    effect += [.50, .30, .10, -.10, -.30, -.50]
                if form == "reversal":
                    base[-1] += 1
                    effect[-1] = -1.6
                yield f"n{n}-b{b:.2f}-{form}", n, n, expit(base), expit(base+effect)
    if not training:
        yield "extreme", 10, 25, np.array([.03]*5+[.92]), np.array([.92]*5+[.03])


def sample(case, index, training):
    _, n0, n1, p0, p1 = case
    rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence(
        [103017 if training else 270307, index])))
    size = (2000 if training else N_TEST, 6)
    return (rng.binomial(n0, p0, size), np.full(6, n0, dtype=np.int64),
            rng.binomial(n1, p1, size), np.full(6, n1, dtype=np.int64))


def save_rows(path, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def train(output):
    rows = []
    training = [(case, sample(case, i, True)) for i, case in enumerate(scenarios(True))]
    for cap in (2, 8, 16):
        for alpha in (.04, .05):
            coverage, widths = [], []
            for case, (x0, n0, x1, n1) in training:
                lo, hi = beta_difference(posterior(x0,n0,cap), posterior(x1,n1,cap), alpha)
                truth = case[4] - case[3]
                coverage.extend(((lo <= truth) & (truth <= hi)).mean(axis=0))
                widths.extend((hi-lo).mean(axis=0))
            rows.append(dict(cap=cap, alpha=alpha, worst=float(min(coverage)),
                             width=float(np.mean(widths))))
    feasible = [r for r in rows if r["worst"] >= .94]
    if feasible:
        choice = min(feasible, key=lambda r:(r["width"], r["cap"], r["alpha"]))
    else:
        choice = min(rows, key=lambda r:(-r["worst"], r["width"], r["cap"], r["alpha"]))
    save_rows(output / "training.csv", rows)
    lock = {k: choice[k] for k in ("cap", "alpha")}
    (output/"choice.json").write_text(json.dumps(lock, indent=2)+"\n")
    return lock


def limits(hits, reps, cells):
    tail = .05 / cells
    lower = beta.ppf(tail, np.maximum(hits,1), reps-hits+1)
    upper = beta.isf(tail, hits+1, np.maximum(reps-hits,1))
    return np.where(hits == 0, 0, lower), np.where(hits == reps, 1, upper)


def compute_rows(case, index, arm_counts, lock, cells):
    x0,n0,x1,n1 = arm_counts
    name, _, _, p0, p1 = case
    truth = p1 - p0
    bounds, _ = evaluate(x0,n0,x1,n1,**lock)
    rows, blocks = [], []
    for method in METHODS:
        lo, hi = bounds[method]
        if not np.all(np.isfinite(lo) & np.isfinite(hi) & (lo <= hi)):
            raise ArithmeticError(f"invalid endpoints in {name} {method}")
        below = np.sum(truth < lo, axis=0)
        above = np.sum(truth > hi, axis=0)
        hits = len(x0) - below - above
        lower, upper = limits(hits, len(x0), cells)
        widths = hi-lo
        blocks.append(widths.mean(axis=1).reshape(-1,BLOCK).mean(axis=1))
        for j in range(6):
            rows.append(dict(scenario=name,index=index,line=j+1,method=method,
                             n0=n0[j],n1=n1[j],p0=p0[j],p1=p1[j],delta=truth[j],
                             reps=len(x0),hits=hits[j],miss_below=below[j],miss_above=above[j],
                             coverage=hits[j]/len(x0),lower=lower[j],upper=upper[j],
                             miss_rate=1-hits[j]/len(x0),miss_lower=1-upper[j],miss_upper=1-lower[j],
                             width=widths[:,j].mean()))
    return rows, np.array(blocks).T


def summarize(rows, blocks):
    by_method = {name:[r for r in rows if r["method"] == name] for name in METHODS}
    # Each bootstrap draw shares all methods, lines and repeats inside each sampled block.
    rng = np.random.Generator(np.random.PCG64(910337))
    bootstrap = np.zeros((1999, len(METHODS)))
    for sample_blocks in blocks:
        chosen = rng.integers(0, len(sample_blocks), size=(len(bootstrap), len(sample_blocks)))
        bootstrap += sample_blocks[chosen].mean(axis=1)
    ratios = bootstrap / bootstrap[:, METHODS.index("newcombe"), None]
    point = blocks.mean(axis=(0,1))
    report = {}
    for i, name in enumerate(METHODS):
        group = by_method[name]
        worst = min(group, key=lambda r:r["coverage"])
        report[name] = dict(mean_coverage=float(np.mean([r["coverage"] for r in group])),
            worst_scenario=worst["scenario"], worst_line=worst["line"],
            worst_coverage=float(worst["coverage"]), worst_lower=float(worst["lower"]),
            worst_upper=float(worst["upper"]), mean_width=float(point[i]),
            width_ratio=float(point[i]/point[METHODS.index("newcombe")]),
            ratio_lower=float(np.quantile(ratios[:,i],.05)), ratio_upper=float(np.quantile(ratios[:,i],.95)),
            below_threshold=sum(int(r["upper"] < .93) for r in group),
            above_threshold=sum(int(r["lower"] >= .93) for r in group),
            unresolved=sum(int(r["lower"] < .93 <= r["upper"]) for r in group))
    main = report["borrow"]
    if main["below_threshold"] or main["ratio_lower"] > .92:
        verdict = "refuted"
    elif main["above_threshold"] == len(by_method["borrow"]) and main["ratio_upper"] <= .92:
        verdict = "supported_on_grid"
    else:
        verdict = "inconclusive"
    return dict(verdict=verdict, methods=report)


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    lock = train(output)
    tests = list(scenarios())
    rows, block_data, raw = [], [], {}
    for i, case in enumerate(tests):
        counts = sample(case, i, False)
        local_rows, blocks = compute_rows(case,i,counts,lock,len(tests)*6)
        rows.extend(local_rows)
        block_data.append(blocks)
        raw[f"case{i:02}"] = np.stack((counts[0],counts[2]), axis=1).astype(np.uint8)
        print(f"{i+1}/{len(tests)} {case[0]}", flush=True)
    np.savez_compressed(output/"counts.npz", **raw)
    block_array = np.array(block_data)
    np.savez_compressed(output/"width_blocks.npz", blocks=block_array, methods=np.array(METHODS))
    save_rows(output/"cells.csv", rows)
    summary = summarize(rows, block_array)
    (output/"summary.json").write_text(json.dumps(summary, indent=2)+"\n")
    print("verdict", summary["verdict"], "cap", lock["cap"], "alpha", lock["alpha"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    run(args.out)
