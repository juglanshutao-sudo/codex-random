"""Aggregate the trial records. Every conditional frequency retains its denominator."""
import csv
import math
from statistics import NormalDist
from numbers import Integral
from scipy.stats import beta

import numpy as np

from study import LIMIT, METHODS, OBSERVABLES, truths


def interval(count, n, level=.95):
    if not n:
        return None, None
    z = NormalDist().inv_cdf((1 + level) / 2)
    v = count / n
    den = 1 + z * z / n
    middle = (v + z * z / (2 * n)) / den
    rad = z * math.sqrt(v * (1 - v) / n + z * z / (4 * n * n)) / den
    return max(0, middle - rad), min(1, middle + rad)


def rate_fields(name, mask, eligible=None):
    eligible = np.ones(len(mask), dtype=bool) if eligible is None else eligible
    num, den = int((mask & eligible).sum()), int(eligible.sum())
    lo, hi = interval(num, den)
    return {name + "_num": num, name + "_den": den, name: num / den if den else None,
            name + "_lo": lo, name + "_hi": hi}


def integer_id(value, field):
    """Accept exact integer identifiers from trial dictionaries or a CSV reader."""
    if isinstance(value, str) and value.isascii() and value.isdecimal():
        return int(value)
    if isinstance(value, Integral) and not isinstance(value, bool) and value >= 0:
        return int(value)
    raise ValueError(f"invalid {field} identifier: {value!r}")


def aligned_records(cells, records, expected_reps=None):
    """Validate the complete rectangular design and order all arms by trial identifier."""
    arms = ("base", "defense", "direct")
    cell_ids = [c.id for c in cells]
    if not cells or len(set(cell_ids)) != len(cell_ids):
        raise ValueError("missing or duplicate cell metadata")
    groups = {(i, arm): {} for i in cell_ids for arm in arms}
    for row in records:
        cell = integer_id(row["cell"], "cell")
        rep = integer_id(row["rep"], "rep")
        arm = row["arm"]
        if (cell, arm) not in groups:
            raise ValueError(f"unexpected cell or arm: {cell}, {arm}")
        group = groups[cell, arm]
        if rep in group:
            raise ValueError(f"duplicate row for cell={cell}, rep={rep}, arm={arm}")
        group[rep] = row
    if expected_reps is None:
        expected_reps = max((max(g, default=-1) for g in groups.values()), default=-1) + 1
    if expected_reps < 1:
        raise ValueError("missing trial records")
    expected = set(range(expected_reps))
    ordered = {}
    for (cell, arm), group in groups.items():
        missing = expected - group.keys()
        unexpected = group.keys() - expected
        if missing or unexpected:
            raise ValueError(f"cell={cell}, arm={arm}: missing {sorted(missing)[:8]}, "
                             f"unexpected {sorted(unexpected)[:8]}")
        ordered[cell, arm] = [group[r] for r in range(expected_reps)]
    return ordered


def summarize(cells, records, defense, expected_reps=None):
    groups = aligned_records(cells, records, expected_reps)
    output, comparisons = [], []
    for cell in cells:
        for obs, truth in zip(OBSERVABLES, truths(cell)):
            for method in METHODS:
                paired = {}
                for arm in ("base", "defense", "direct"):
                    if arm == "direct" and method != "raw":
                        continue
                    rows = groups[cell.id, arm]
                    states = np.array([r["status"] for r in rows])
                    nohit = np.array([int(r["latent"]) == 0 for r in rows])
                    coverage_gap = np.array([int(r["regional"]) == 0 for r in rows])
                    estimate = np.array([float(r[f"{method}_{obs}"]) for r in rows])
                    err = estimate - truth
                    bad = np.abs(err) > LIMIT
                    passed = states == "pass"
                    silent = bad & passed
                    visit_prob = {"base": cell.q, "defense": (1 - defense) * cell.q,
                                  "direct": cell.p}[arm]
                    result = dict(cell=cell.id, arm=arm, obs=obs, method=method,
                                  truth=truth, mean_estimate=np.mean(estimate),
                                  rmse=np.sqrt(np.mean(err ** 2)), mae=np.abs(err).mean(),
                                  theory_nohit=(1 - visit_prob) ** cell.n)
                    for name, event, condition in [
                        ("bad", bad, None), ("nohit", nohit, None), ("empty_region", coverage_gap, None),
                        ("bad_given_nohit", bad, nohit)
                    ]:
                        result.update(rate_fields(name, event, condition))
                    if arm != "direct":
                        for name, event, condition in [
                            ("pass", passed, None), ("warn", states == "warn", None),
                            ("indeterminate", states == "indeterminate", None),
                            ("silent", silent, None), ("silent_given_nohit", silent, nohit),
                            ("bad_given_pass", bad, passed), ("sensitivity", states == "warn", bad)
                        ]:
                            result.update(rate_fields(name, event, condition))
                        paired[arm] = {"silent": silent, "bad": bad}
                    output.append(result)
                for metric in ("silent", "bad"):
                    a, b = paired["base"][metric], paired["defense"][metric]
                    n = len(a)
                    positive, negative = int((a & ~b).sum()), int((~a & b).sum())
                    # Two 97.5% Clopper–Pearson bounds via Bonferroni for two discordant proportions.
                    def bounds(k):
                        return (0 if not k else beta.ppf(.0125, k, n-k+1),
                                1 if k == n else beta.ppf(.9875, k+1, n-k))
                    pl, pu = bounds(positive)
                    nl, nu = bounds(negative)
                    comparisons.append(dict(cell=cell.id, obs=obs, method=method, metric=metric,
                                            pairs=n, only_base=positive, only_defense=negative,
                                            base_minus_defense=(positive-negative)/n,
                                            lo=pl-nu, hi=pu-nl))
    return output, comparisons


def write_csv(path, rows):
    fields = list(dict.fromkeys(k for r in rows for k in r))
    with path.open("w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fields)
        writer.writeheader()
        writer.writerows(rows)


def plot(cells, summary, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter

    rows = [r for r in summary if r["method"] == "raw" and r["obs"] == "region"]
    lookup = {(r["cell"],r["arm"]):r for r in rows}
    if len(cells) > 1:
        focus = [c for c in cells if c.label == "factorial" and c.d == 9 and c.p == .35 and c.n == 1024]
    else:
        focus = cells
    fig, axs = plt.subplots(1,2,figsize=(9,4.3),layout="constrained")
    for ax,metric,title in zip(axs, ["silent","bad"], ["Passed diagnostics AND large error", "Large regional error"]):
        xs = np.arange(len(focus))
        arms = ["base","defense"] + (["direct"] if metric == "bad" else [])
        for j,arm in enumerate(arms):
            rows = [lookup[c.id,arm] for c in focus]
            vals = np.array([r[metric] for r in rows])
            errs = np.array([[r[metric]-r[metric+"_lo"] for r in rows],
                             [r[metric+"_hi"]-r[metric] for r in rows]])
            ax.errorbar(xs+(j-(len(arms)-1)/2)*.15,vals,yerr=np.maximum(errs,0),fmt="o",
                        capsize=4,label=arm,color={"base":"#ad462f","defense":"#087864","direct":"#535991"}[arm])
        ax.set_xticks(xs,[str(c.q) for c in focus])
        ax.set_xlim(-.5,len(focus)-.5)
        ax.set_xlabel("Proposal secondary mass q")
        ax.yaxis.set_major_formatter(PercentFormatter(1))
        ax.set_ylim(-.04,1.04)
        ax.grid(axis="y",alpha=.22)
        ax.set_title(title,fontsize=12)
        ax.legend(loc="center right")
    c=focus[0]
    fig.suptitle(f"Unseen mode   |   d = {c.d:g}    p = {c.p:g}    N = {c.n}    •    Wilson 95% intervals",
                 fontsize=14,fontweight="bold")
    fig.savefig(path,dpi=150)
    plt.close(fig)
