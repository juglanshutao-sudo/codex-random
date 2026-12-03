"""Inspect a cross-sectional wedge calendar or rank feasible rollout schedules."""
import argparse
import csv
import itertools
import json
import math
from pathlib import Path

import numpy as np


MODELS = ("none", "linear", "period")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def integer(value):
    return type(value) is int


def rows_of_size(value, n, t):
    if integer(value):
        value = [[value] * t for _ in range(n)]
    require(isinstance(value, list) and len(value) == n and
            all(isinstance(row, list) and len(row) == t and
                all(integer(x) and 1 <= x <= 10**9 for x in row) for row in value),
            "size must be 1..1e9 per cell, given as one integer or a cluster × period table")
    return np.array(value)


class Calendar:
    def __init__(self, cfg):
        require(isinstance(cfg, dict), "calendar must be a JSON object")
        self.names = cfg["clusters"]
        require(isinstance(self.names, list) and self.names and
                all(isinstance(x, str) and x.strip() for x in self.names) and
                len(set(self.names)) == len(self.names), "clusters must have unique nonempty names")
        self.t = cfg["periods"]
        require(integer(self.t) and self.t >= 2 and len(self.names) * self.t <= 400,
                "at least two periods and at most 400 cells")
        self.switch = cfg["switch"]
        require(isinstance(self.switch, list) and len(self.switch) == len(self.names) and
                all(integer(x) and 2 <= x <= self.t for x in self.switch),
                "switch needs one first treated period per cluster in [2, periods]")
        self.sizes = rows_of_size(cfg["size"], len(self.names), self.t)
        self.rho, self.decay = cfg["icc"], cfg.get("decay", 1)
        require(type(self.rho) in (int, float) and 0 <= self.rho < 1 and
                type(self.decay) in (int, float) and 0 <= self.decay <= 1,
                "icc must be in [0,1), decay in [0,1]")
        self.masks = {}
        masks = cfg.get("masks", {"complete": []})
        require(isinstance(masks, dict) and masks.get("complete") == [],
                "masks must include the empty complete scenario")
        for label, cells in masks.items():
            require(isinstance(cells, list) and label.strip(), "mask needs a name and a cell list")
            lost = set()
            for cell in cells:
                require(isinstance(cell, list) and len(cell) == 2 and cell[0] in self.names and
                        integer(cell[1]) and 1 <= cell[1] <= self.t,
                        f"invalid [cluster, period] in mask {label}")
                lost.add((self.names.index(cell[0]), cell[1] - 1))
            require(len(lost) == len(cells), f"duplicate deletion in {label}")
            self.masks[label] = lost
        self.search_cfg = cfg.get("search", {})

    def labels(self, cells):
        return [[self.names[c], p + 1] for c, p in cells]


class Frame:
    """Cache the observed coordinates, covariance factor and whitened time terms."""
    def __init__(self, calendar, missing, model="period"):
        self.cal = calendar
        n, t = calendar.sizes.shape
        self.cells = [(i, j) for i in range(n) for j in range(t) if (i, j) not in missing]
        self.c = np.array([i for i, _ in self.cells], dtype=int)
        self.p = np.array([j for _, j in self.cells], dtype=int)
        sizes = calendar.sizes[self.c, self.p]
        self.n_people = int(sizes.sum())
        self.model = model
        if model == "period":
            self.z = np.eye(t)[self.p]
        elif model == "linear":
            self.z = np.column_stack([np.ones(len(self.p)), self.p])
        elif model == "none":
            self.z = np.ones((len(self.p), 1))
        else:
            raise ValueError("unknown time model")
        # Lambda_min is bounded below by the independent sampling variance;
        # lambda_max is bounded above by the largest row sum. Switch before
        # double precision can erase the positive diagonal during construction.
        self.precise = None
        self.factor = None
        floor = (1 - calendar.rho) / max(sizes, default=1)
        bound = (t * calendar.rho + (1 - calendar.rho) / min(sizes, default=1)) / floor
        if self.cells and bound > 1e7:
            from precision import PrecisionGLS
            self.precise = PrecisionGLS(self)
        else:
            delta = abs(self.p[:, None] - self.p)
            cov = float(calendar.rho) * (self.c[:, None] == self.c) * calendar.decay**delta
            cov += np.diag((1 - calendar.rho) / sizes)
            self.factor = np.linalg.cholesky(cov)
            self.zw = np.linalg.solve(self.factor, self.z)
        self.rank = int(np.linalg.matrix_rank(self.z)) if self.cells else 0

    def fit(self, switch):
        x = (self.p + 1 >= np.array(switch)[self.c]).astype(float)
        design = np.column_stack([self.z, x])
        rank_x = int(np.linalg.matrix_rank(design)) if self.cells else 0
        mixed = [j + 1 for j in np.unique(self.p) if np.unique(x[self.p == j]).size == 2]
        answer = {"observed_cells": len(x), "observed_people": self.n_people,
                  "time_rank": self.rank, "augmented_rank": rank_x,
                  "mixed_periods": [int(v) for v in mixed],
                  "estimable": rank_x > self.rank, "information": 0.0, "se": None}
        if self.rank == rank_x:
            coef = np.linalg.lstsq(self.z, x, rcond=None)[0]
            answer["alias_time_coefficients"] = coef.tolist()
            return answer, None
        if self.precise is None:
            xw = np.linalg.solve(self.factor, x)
            residual = xw - self.zw @ np.linalg.lstsq(self.zw, xw, rcond=None)[0]
            info = float(residual @ residual)
            share = info / float(xw @ xw)
            weights = np.linalg.solve(self.factor.T, residual / info)
            backend = "binary64-cholesky"
        else:
            info, share, weights = self.precise.fit(x)
            backend = "80-digit-block-gls"
        answer.update(information=info, se=1 / math.sqrt(info), numerical_backend=backend,
                      residual_energy_fraction=share, weak_numerical_contrast=share < 1e-8)
        return answer, weights

    def minimal_loss(self, switch):
        """Choose the smaller treatment arm in each observed period. Exact for period FE."""
        witness = []
        for j in range(self.cal.t):
            active = [c for c, t in self.cells if t == j and j + 1 >= switch[c]]
            control = [c for c, t in self.cells if t == j and j + 1 < switch[c]]
            minority = active if len(active) <= len(control) else control
            witness.extend((c, j) for c in minority)
        return self.cal.labels(witness)


def inspect(cal, label, model):
    require(label in cal.masks, f"unknown mask {label}")
    f = Frame(cal, cal.masks[label], model)
    result, w = f.fit(cal.switch)
    result.update(mask=label, time_model=model, switch=dict(zip(cal.names, cal.switch)))
    if model == "period":
        result["minimum_extra_deletions_to_alias"] = f.minimal_loss(cal.switch)
    if w is not None:
        result["cell_weights"] = [dict(cluster=cal.names[c], period=p+1, weight=float(v))
                                  for (c,p), v in zip(f.cells, w)]
    return result


def enumerate_designs(cal):
    cfg = cal.search_cfg
    require(isinstance(cfg, dict), "search must be an object")
    cap, total = cfg.get("cap"), cfg.get("switch_sum")
    require(integer(cap) and cap > 0 and integer(total),
            "search requires positive integer cap and integer switch_sum")
    require((cal.t - 1)**len(cal.names) <= 100000,
            "exact search supports at most 100000 candidate tuples before filters")
    frames = {name: Frame(cal, mask) for name, mask in cal.masks.items()}
    records = []
    for seq in itertools.product(range(2, cal.t + 1), repeat=len(cal.names)):
        if sum(seq) != total or max(seq.count(s) for s in seq) > cap:
            continue
        info = {name: f.fit(seq)[0]["information"] for name, f in frames.items()}
        worst = min(info, key=info.get)
        records.append((seq, info, worst))
    require(records, "no feasible rollout satisfies cap and switch_sum")
    return records


def summary(records):
    complete = max(info["complete"] for _, info, _ in records)
    tied = [r for r in records if math.isclose(r[1]["complete"], complete, rel_tol=1e-10)]
    worst = lambda r: r[1][r[2]]
    peak = max(map(worst, records))
    robust = next(r for r in records if math.isclose(worst(r), peak, rel_tol=1e-10))
    primary = max(map(worst, tied))
    complete_best = next(r for r in tied if math.isclose(worst(r), primary, rel_tol=1e-10))
    def pack(r):
        return {"switch": r[0], "by_mask": r[1], "worst_mask": r[2], "minimum_info": worst(r)}
    return {"feasible_count": len(records), "complete_optimum_ties": len(tied),
            "canonical_complete_optimum": pack(tied[0]), "best_break_of_complete_tie": pack(complete_best),
            "minimax": pack(robust), "worst_feasible": pack(min(records, key=worst)),
            "minimum_info_relative_gain_vs_best_complete_tie": peak/primary - 1 if primary else None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["inspect","search"])
    parser.add_argument("calendar", type=Path)
    parser.add_argument("--mask", default="complete")
    parser.add_argument("--time", choices=MODELS, default="period")
    parser.add_argument("--csv", type=Path, help="search: write every schedule and scenario")
    args = parser.parse_args()
    try:
        cal = Calendar(json.loads(args.calendar.read_text()))
        if args.command == "inspect":
            require(args.csv is None, "--csv is for search only")
            result = inspect(cal, args.mask, args.time)
        else:
            require(args.mask == "complete" and args.time == "period",
                    "search uses all listed masks and categorical time")
            records = enumerate_designs(cal)
            result = summary(records)
            if args.csv:
                with args.csv.open("w", newline="") as stream:
                    out = csv.writer(stream)
                    out.writerow(["switch", "scenario", "information"])
                    for seq, values, _ in records:
                        out.writerows([",".join(map(str,seq)), k, v] for k,v in values.items())
        print(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False))
    except (ValueError, KeyError, OSError, np.linalg.LinAlgError) as exc:
        parser.exit(2, f"calendar: {exc}\n")


if __name__ == "__main__":
    main()
