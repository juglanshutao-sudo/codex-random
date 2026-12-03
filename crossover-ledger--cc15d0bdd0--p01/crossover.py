"""AB/BA synthetic device-learning study. Positive effects favor B."""
import argparse
import csv
from dataclasses import dataclass
import json
import math
from pathlib import Path
import sys

import numpy as np


@dataclass(frozen=True)
class Design:
    ab: int = 48
    ba: int = 48
    effect: float = 2.0
    practice: float = 3.0
    delta: float = 0.0
    person_sd: float = 3.0
    error_sd: float = 2.0
    error_corr: float = 0.0

    def __post_init__(self):
        if min(self.ab, self.ba) < 1:
            raise ValueError("each sequence must have at least one participant")
        if min(self.person_sd, self.error_sd) < 0:
            raise ValueError("standard deviations must be nonnegative")
        if not -1 <= self.error_corr <= 1:
            raise ValueError("error correlation must be in [-1, 1]")
        if not all(math.isfinite(x) for x in (self.effect, self.practice, self.delta,
                                               self.person_sd, self.error_sd)):
            raise ValueError("all design parameters must be finite")

    def theory(self):
        r = 1 / self.ab + 1 / self.ba
        paired = self.error_sd**2 * (1 - self.error_corr) * r / 2
        first = (self.person_sd**2 + self.error_sd**2) * r
        frac = self.ab / (self.ab + self.ba)
        return {
            "paired_bias": self.delta / 2, "first_bias": 0.0,
            "pooled_bias": self.delta / 2 + (2*frac-1)*self.practice,
            "paired_variance": paired, "first_variance": first,
            "paired_mse": paired + self.delta**2/4, "first_mse": first,
            "equal_mse_abs_delta": 2 * math.sqrt(first-paired),
        }


def scores(rng, d, sequence, count, trials):
    """Draw person intercepts and two within-person errors with the requested correlation."""
    shape = (trials, count)
    person = 50 + rng.normal(0, d.person_sd, shape)
    error1 = rng.normal(0, d.error_sd, shape)
    error2 = rng.normal(0, d.error_sd, shape)
    if d.error_corr != 0:
        error2 = d.error_corr*error1 + math.sqrt(1-d.error_corr**2)*error2
    first = person + error1
    second = person + error2 + d.practice
    if sequence == "AB":
        second += d.effect + d.delta / 2
    else:
        first += d.effect
        second -= d.delta / 2
    return first, second


def period_means(d, repetitions, seed):
    if repetitions < 2:
        raise ValueError("simulation requires at least two repetitions")
    rng = np.random.default_rng(seed)
    output = np.empty((repetitions, 4))
    step = min(256, max(1, 500000 // max(d.ab, d.ba)))
    for start in range(0, repetitions, step):
        stop = min(start + step, repetitions)
        for column, (sequence, size) in enumerate((("AB", d.ab), ("BA", d.ba))):
            first, second = scores(rng, d, sequence, size, stop-start)
            output[start:stop, 2*column] = first.mean(axis=1)
            output[start:stop, 2*column+1] = second.mean(axis=1)
    return output


def estimates(means, ab, ba):
    a1, b2, b1, a2 = np.asarray(means).T
    diff_ab = b2 - a1
    diff_ba = b1 - a2
    return {"paired": (diff_ab + diff_ba)/2, "first": b1 - a1,
            "pooled": (ab*diff_ab + ba*diff_ba)/(ab + ba)}


def summarize(means, d):
    estim = estimates(means, d.ab, d.ba)
    row = dict(d.__dict__, repetitions=len(means))
    if d.error_corr == 0:
        # The registered independent-error grid retains its original CSV schema.
        del row["error_corr"]
    row.update(d.theory())
    for name, vals in estim.items():
        err = vals - d.effect
        row[name+"_emp_bias"] = float(err.mean())
        row[name+"_emp_variance"] = float(vals.var(ddof=1))
        row[name+"_bias_mcse"] = float(vals.std(ddof=1) / math.sqrt(len(vals)))
        row[name+"_emp_mse"] = float(np.mean(err**2))
        for p in (.05, .5, .95):
            row[f"{name}_q{int(p*100):02d}"] = float(np.quantile(vals, p))
    gap = (estim["paired"]-d.effect)**2 - (estim["first"]-d.effect)**2
    row["mse_gap"] = float(gap.mean())
    row["gap_mcse"] = float(gap.std(ddof=1)/math.sqrt(len(gap)))
    return row


def write_trial(path, d, seed):
    rng = np.random.default_rng(seed)
    with Path(path).open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(("id", "sequence", "period1", "period2"))
        for seq, n in (("AB", d.ab), ("BA", d.ba)):
            first, second = scores(rng, d, seq, n, 1)
            for i, (a, b) in enumerate(zip(first[0], second[0]), start=1):
                writer.writerow((f"{seq}-{i:04d}", seq, a, b))


def read_trial(path):
    groups = {"AB": [], "BA": []}
    ids = set()
    with Path(path).open(newline="", encoding="utf-8-sig") as file:
        rows = csv.DictReader(file)
        required = ("id", "sequence", "period1", "period2")
        header = rows.fieldnames or []
        duplicate = [name for name in required if header.count(name) > 1]
        if duplicate:
            raise ValueError("CSV header repeats required field(s): " + ", ".join(duplicate))
        if not set(required).issubset(header):
            raise ValueError("CSV requires id,sequence,period1,period2")
        for i, row in enumerate(rows, start=2):
            if row["sequence"] not in groups:
                raise ValueError(f"row {i}: unknown sequence")
            if not row["id"] or row["id"] in ids:
                raise ValueError(f"row {i}: missing or repeated participant id")
            try:
                values = tuple(float(row[col]) for col in ("period1", "period2"))
            except (ValueError, TypeError) as exc:
                raise ValueError(f"row {i}: two complete numeric scores required") from exc
            if not all(map(math.isfinite, values)):
                raise ValueError(f"row {i}: nonfinite score")
            ids.add(row["id"])
            groups[row["sequence"]].append(values)
    if not all(groups.values()):
        raise ValueError("data must include complete AB and BA sequences")
    sizes = {s: len(v) for s, v in groups.items()}
    means = {s: np.mean(v, axis=0).tolist() for s, v in groups.items()}
    return {"n": sizes, "period_means": means,
            "B_minus_A": estimates(means["AB"]+means["BA"], sizes["AB"], sizes["BA"])}


def design_arguments(parser):
    for name, default, desc in [
        ("ab", 48, "AB sequence count"), ("ba", 48, "BA sequence count"),
        ("effect", 2., "direct B minus A"), ("practice", 3., "period-two practice gain"),
        ("delta", 0., "residual after A minus residual after B"),
        ("person-sd", 3., "between-person SD"), ("error-sd", 2., "measurement SD"),
        ("error-corr", 0., "correlation of period errors after removing the person intercept"),
    ]:
        parser.add_argument("--"+name, type=type(default), default=default, help=desc)
    parser.add_argument("--seed", type=int, default=61202)


def main(args=None):
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    sample = actions.add_parser("sample", help="write one synthetic participant-level CSV")
    design_arguments(sample)
    sample.add_argument("output")
    sc = actions.add_parser("scenario", help="compare simulated and analytic risks")
    design_arguments(sc)
    sc.add_argument("--repetitions", type=int, default=10000)
    analyze = actions.add_parser("analyze", help="show sequence means and B-minus-A estimates")
    analyze.add_argument("csv")
    opt = parser.parse_args(args)
    if opt.action == "analyze":
        result = read_trial(opt.csv)
    else:
        d = Design(**{k: getattr(opt, k) for k in Design.__dataclass_fields__})
        if opt.seed < 0:
            raise ValueError("seed must be nonnegative")
        if opt.action == "sample":
            write_trial(opt.output, d, opt.seed)
            result = read_trial(opt.output)
        else:
            result = summarize(period_means(d, opt.repetitions, opt.seed), d)
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as error:
        sys.exit(str(error))
