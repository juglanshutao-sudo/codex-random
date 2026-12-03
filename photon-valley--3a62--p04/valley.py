"""Valley detection on fixed-exposure 32-bin photon histograms."""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.special import xlogy

NBIN = 32
METHODS = ("cross", "reuse", "blocks")
# Tuple holds the start of left shoulder, start/end of valley and end of right shoulder.
REGIONS = np.array([(c-v//2-w, c-v//2, c+v//2, c+v//2+w)
                    for c in range(11, 22) for v in (2, 4, 6) for w in (2, 3, 4)])


def prefix(counts):
    return np.pad(np.cumsum(counts, axis=1), ((0, 0), (1, 0)))


def contrast(a, wa, b, wb):
    """Signed two-sample Poisson rate score, with zero for a wholly empty pair."""
    var = (a + b) / (wa + wb) * (1 / wa + 1 / wb)
    return np.divide(a / wa - b / wb, np.sqrt(var),
                     out=np.zeros_like(var, dtype=float), where=var > 0)


def region_scores(counts):
    sums = prefix(counts)
    l, m, n, r = REGIONS.T
    left, low, right = sums[:, m]-sums[:, l], sums[:, n]-sums[:, m], sums[:, r]-sums[:, n]
    return np.minimum(contrast(left, m-l, low, n-m), contrast(right, r-n, low, n-m))


def segment(counts, penalty=1.1):
    """Optimal penalized Poisson partition at bin edges for every row."""
    paths = np.zeros((len(counts), NBIN+1), dtype=int)
    best = np.zeros(paths.shape)
    sums = prefix(counts)
    rows = np.arange(len(counts))
    for end in range(1, NBIN+1):
        width = end - np.arange(end)
        events = sums[:, end, None] - sums[:, :end]
        choices = best[:, :end] + xlogy(events, events / width) - penalty
        paths[:, end] = choices.argmax(axis=1)
        best[:, end] = choices[rows, paths[:, end]]
    return paths


def recover(path):
    edges = [len(path)-1]
    while edges[-1] > 0:
        edges.append(int(path[edges[-1]]))
    return edges[::-1]


def block_scores(counts):
    partitions = [recover(path) for path in segment(counts)]
    sums = prefix(counts)
    values = np.zeros(len(counts))
    for i, edges in enumerate(partitions):
        if len(edges) < 4:
            continue
        n = np.diff(sums[i, edges])
        w = np.diff(edges)
        sides = np.minimum(contrast(n[:-2], w[:-2], n[1:-1], w[1:-1]),
                           contrast(n[2:], w[2:], n[1:-1], w[1:-1]))
        values[i] = max(0, sides.max())
    return values, partitions


def evaluate(a, b):
    scores_a, scores_b = region_scores(a), region_scores(b)
    pooled = region_scores(a+b)
    pick_a, pick_b, pick_full = (scores.argmax(axis=1) for scores in (scores_a, scores_b, pooled))
    row = np.arange(len(a))
    scored_b, scored_a = scores_b[row, pick_a], scores_a[row, pick_b]
    block, edges = block_scores(a+b)
    scores = np.column_stack(((scored_b + scored_a) / 2, pooled[row, pick_full], block))
    return scores, (pick_a, pick_b, pick_full, scored_b, scored_a, edges)


def cutoff(scores, tie, alpha=.05):
    rank = int(np.ceil((len(scores)+1)*(1-alpha)))
    if rank > len(scores):
        raise ValueError("insufficient calibration rows for this alpha")
    index = np.lexsort((tie, scores))[rank-1]
    return [float(scores[index]), float(tie[index])]


def decide(scores, tie, threshold):
    score, u = threshold
    return (scores > score) | ((scores == score) & (tie > u))


def validated_counts(value):
    if not isinstance(value, list) or len(value) != NBIN:
        raise ValueError(f"counts must be a list of {NBIN} integers")
    if any(type(v) is not int or not 0 <= v <= 10**8 for v in value):
        raise ValueError("counts must be integers between 0 and 100000000")
    return np.array(value, dtype=np.int64)


def inspect_sample(payload, thresholds):
    if not isinstance(payload, dict):
        raise ValueError("input must be a JSON object")
    counts = validated_counts(payload.get("counts"))
    budget = payload.get("signal_budget")
    if type(budget) is not int or str(budget) not in thresholds:
        raise ValueError("signal_budget must identify a calibrated simulation budget (48 or 120)")
    seed = payload.get("seed")
    if type(seed) is not int or seed < 0:
        raise ValueError("seed must be a nonnegative integer")
    split_seed, tie_seed = np.random.SeedSequence(seed).spawn(2)
    a = np.random.default_rng(split_seed).binomial(counts, .5)
    u = float(np.random.default_rng(tie_seed).uniform())
    return describe(a, counts-a, u, thresholds[str(budget)])


def describe(a, b, u, cutoffs):
    score, details = evaluate(a[None, :], b[None, :])
    pa, pb, pf, sb, sa, edges = details
    return {
        "total":int((a+b).sum()), "counts_A":a.tolist(), "counts_B":b.tolist(), "tie":u,
        "selected_A":REGIONS[pa[0]].tolist(), "selected_B":REGIONS[pb[0]].tolist(),
        "selected_full":REGIONS[pf[0]].tolist(), "held_scores_B_A":[float(sb[0]), float(sa[0])],
        "block_edges":edges[0],
        "methods":{name:{"score":float(score[0,j]), "threshold":cutoffs[name],
                         "trigger":bool(decide(score[0,j], u, cutoffs[name]))}
                   for j, name in enumerate(METHODS)}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sample", type=Path, help="JSON with counts, signal_budget, and seed")
    parser.add_argument("--thresholds", type=Path, default=Path(__file__).parent / "results/thresholds.json")
    args = parser.parse_args()
    try:
        result = inspect_sample(json.loads(args.sample.read_text()), json.loads(args.thresholds.read_text()))
    except (ValueError, OSError, KeyError, TypeError) as exc:
        parser.exit(2, f"input error: {exc}\n")
    print(json.dumps(result, indent=2))
