"""Trace paired losses in a saved run back to their original trial."""
import csv
from dataclasses import dataclass
import gzip
import itertools
import math
from statistics import fmean, median

from study import load_design, method_name, trial_seed


@dataclass(frozen=True)
class PairLoss:
    trial: int
    ols_error: float
    deming_error: float
    covariance: float
    slope: float

    @property
    def delta(self):
        return self.deming_error - self.ols_error


def summarize(seed, n, beta, sx, sy, trials):
    # Trials are sorted by their zero-based index; max resolves ties to earliest.
    worst = max(trials, key=lambda row: row.delta)
    deltas = [row.delta for row in trials]
    others = [row.delta for row in trials if row.trial != worst.trial]
    return dict(seed=seed, n=n, beta=beta, sx=sx, sy=sy, repeats=len(trials),
                mae_ols=fmean(row.ols_error for row in trials),
                mae_deming=fmean(row.deming_error for row in trials),
                delta_mae=fmean(deltas), median_delta=median(deltas),
                deming_wins=sum(delta < 0 for delta in deltas),
                ties=sum(delta == 0 for delta in deltas),
                worst_trial=worst.trial, worst_cov_xy=worst.covariance,
                worst_deming_slope=worst.slope, worst_delta=worst.delta,
                delta_without_worst=fmean(others) if others else None)


def risk_rows(run):
    config = load_design(run/"design.json")
    known_ratio = next(k for k in config["ratio_factors"] if k == 1)
    fit = method_name(known_ratio)
    cells = itertools.product(config["seeds"], config["sample_sizes"], config["slopes"],
                              config["sigma_x"], config["sigma_y"])
    groups = {cell: {} for cell in cells}
    with gzip.open(run/"trials.csv.gz", "rt", encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        required = {"seed","n","beta","sx","sy","trial","trial_seed","ols","xy",fit}
        if not required.issubset(reader.fieldnames or ()):
            raise ValueError("trials.csv.gz is missing paired observations or slope columns")
        for row in reader:
            if any(row[k] in (None, "") for k in required):
                raise ValueError(f"incomplete observation at data row {reader.line_num}")
            seed, n, trial = int(row["seed"]), int(row["n"]), int(row["trial"])
            beta, sx, sy = float(row["beta"]), float(row["sx"]), float(row["sy"])
            key = (seed,n,beta,sx,sy)
            if key not in groups or not 0 <= trial < config["repeats"]:
                raise ValueError(f"unexpected trial at data row {reader.line_num}")
            if trial in groups[key] or trial_seed(seed,n,trial) != int(row["trial_seed"]):
                raise ValueError(f"duplicate trial or mismatched seed at data row {reader.line_num}")
            ols, deming, xy = float(row["ols"]), float(row[fit]), float(row["xy"])
            if not all(map(math.isfinite,(ols,deming,xy))):
                raise ValueError(f"non-finite sample values at data row {reader.line_num}")
            groups[key][trial] = PairLoss(trial,abs(ols-beta),abs(deming-beta),xy,deming)
    for key, rows in groups.items():
        if len(rows) != config["repeats"]:
            raise ValueError(f"incomplete trials for seed,n,beta,sx,sy={key}")
    return [summarize(*key,[rows[i] for i in range(config["repeats"])]) for key,rows in groups.items()]
