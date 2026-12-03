"""Synthetic zero-coupon cash-flow hedges. Rates are decimal, times in years."""
import argparse
import json
from dataclasses import dataclass
from math import exp, fsum, pi, sin
from pathlib import Path

import numpy as np

SHAPES = ("parallel", "twist", "butterfly", "between_keys")
STRATEGIES = ("funding", "duration", "key_rates")
BP = 1e-4


def numbers(values, label, low, high):
    if not isinstance(values, list) or not values:
        raise ValueError(f"{label} must be a nonempty list")
    if any(type(x) not in (int, float) or not low <= x <= high for x in values):
        raise ValueError(f"{label}: finite numbers in [{low:g}, {high:g}] required")
    return np.array(values, dtype=float)


def sorted_terms(values, label):
    out = numbers(values, label, 0.001, 100)
    if np.any(np.diff(out) <= 0):
        raise ValueError(f"{label} must be strictly increasing")
    return out


@dataclass
class Market:
    assets: np.ndarray
    liabilities: np.ndarray
    amounts: np.ndarray
    keys: np.ndarray
    curve_terms: np.ndarray
    rates: np.ndarray
    shocks: np.ndarray
    holdout: int

    @classmethod
    def read(cls, doc):
        fields = {"assets_years", "liabilities", "keys_years", "base_curve", "shock_bp"}
        if not isinstance(doc, dict) or not fields <= doc.keys() or doc.keys()-fields-{"holdout_interval"}:
            raise ValueError(f"required fields: {', '.join(sorted(fields))}")
        for name in ("liabilities", "base_curve"):
            rows = doc[name]
            if not isinstance(rows, list) or not rows or any(
                    not isinstance(row, list) or len(row) != 2 for row in rows):
                raise ValueError(f"{name}: supply [year, value] pairs")
        terms, amounts = map(list, zip(*doc["liabilities"]))
        curve, rates = map(list, zip(*doc["base_curve"]))
        keys = sorted_terms(doc["keys_years"], "keys_years")
        if len(keys) < 3:
            raise ValueError("at least three key rates needed for butterfly scenarios")
        interval = doc.get("holdout_interval", 1)
        if type(interval) is not int or not 1 <= interval < len(keys):
            raise ValueError("holdout_interval must be a 1-based key-interval number")
        return cls(sorted_terms(doc["assets_years"], "assets_years"),
                   numbers(terms, "liability years", 0.001, 100),
                   numbers(amounts, "positive liabilities", 1e-100, 1e100),
                   keys, sorted_terms(curve, "base curve terms"),
                   numbers(rates, "decimal spot rates", -0.3, 0.3),
                   numbers(doc["shock_bp"], "shock_bp", -1000, 1000), interval-1)

    def base(self, terms):
        return np.interp(terms, self.curve_terms, self.rates)

    def hats(self, terms):
        return np.array([np.interp(terms, self.keys, row) for row in np.eye(len(self.keys))])

    def shape(self, terms, name):
        if name == "parallel":
            return np.ones(len(terms))
        if name == "between_keys":
            left, right = self.keys[self.holdout:self.holdout+2]
            u = np.clip((terms-left)/(right-left), 0, 1)
            return np.array([sin(pi*x)**2 if 0 < x < 1 else 0 for x in u])
        if name == "twist":
            shifts = 2*(self.keys-self.keys[0])/(self.keys[-1]-self.keys[0])-1
        elif name == "butterfly":
            # A tent with its interior peak at an actual key rate.
            mid = self.keys[len(self.keys)//2]
            shifts = np.interp(self.keys, [self.keys[0], mid, self.keys[-1]], [-1, 1, -1])
        else:
            raise ValueError(f"unknown shock shape: {name}")
        return np.interp(terms, self.keys, shifts)


def price(terms, face, rates):
    """Full revaluation from faces, with no sensitivity inputs."""
    return fsum(float(c)*exp(-float(t)*float(r)) for t, c, r in zip(terms, face, rates, strict=True))


def solve(matrix, target):
    """Closest initial market-value allocation to equal funding, subject to A w = b."""
    scale = np.maximum(np.max(np.abs(matrix), axis=1), np.abs(target))
    scale[scale == 0] = 1
    a, b = matrix / scale[:, None], target / scale
    prior = np.full(a.shape[1], 1/a.shape[1])
    u, s, vt = np.linalg.svd(a, full_matrices=False)
    keep = s > s[0]*1e-12
    correction = vt[keep].T @ ((u[:, keep].T @ (b-a@prior))/s[keep])
    w = prior+correction
    residual = float(np.max(np.abs(a@w-b)))
    condition = float(s[0]/s[keep][-1])
    if condition > 1e8:
        status = "ill_conditioned"
    elif residual > 1e-9:
        status = "unmatched"
    else:
        status = "matched"
    report = dict(status=status, rank=int(np.sum(keep)), constraints=len(b),
                  retained_condition=condition, scaled_residual=residual)
    return w, report


def run(doc):
    m = Market.read(doc)
    ta, tl = m.assets, m.liabilities
    ra, rl = m.base(ta), m.base(tl)
    base_liability = price(tl, m.amounts, rl)
    shares = m.amounts*np.exp(-tl*rl)/base_liability
    hats_a, hats_l = m.hats(ta), m.hats(tl)
    key_a = hats_a*ta
    key_l = (hats_l*tl)@shares
    cash_dates = np.union1d(ta, tl)
    liability_by_date = np.zeros(len(cash_dates))
    np.add.at(liability_by_date, np.searchsorted(cash_dates, tl), m.amounts)
    replica_available = bool(np.all(np.isin(tl, ta)))
    holdout_keys = m.keys[m.holdout:m.holdout+2]
    dates = np.unique(np.concatenate((ta, tl, m.keys, m.curve_terms,
                                      np.linspace(*holdout_keys, 11))))
    report = dict(input=doc, liability_pv0=base_liability, positions={}, observations=[],
                  cashflow_replica_available=replica_available, holdout_years=holdout_keys.tolist(),
                  shape_profiles=dict(years=dates.tolist(), base_rate=m.base(dates).tolist(),
                                      unit_shapes={name:m.shape(dates,name).tolist() for name in SHAPES}))
    for strategy in STRATEGIES:
        rows = [np.ones(len(ta))]
        targets = [1.]
        if strategy == "duration":
            rows.append(ta)
            targets.append(float(tl@shares))
        if strategy == "key_rates":
            rows.extend(key_a)
            targets.extend(key_l)
        weights, info = solve(np.array(rows), np.array(targets))
        report["positions"][strategy] = info
        if info["status"] != "matched":
            continue
        face = weights*base_liability*np.exp(ta*ra)
        net_face = -liability_by_date.copy()
        net_face[np.searchsorted(cash_dates, ta)] += face
        mismatch = float(np.sum(np.abs(net_face))/np.sum(liability_by_date))
        net_key = (key_a@weights-key_l)*base_liability*BP
        surplus0 = price(ta, face, ra)-base_liability
        info.update(pv_weights=weights.tolist(), face_amounts=face.tolist(),
                    gross_pv_weight=float(np.sum(np.abs(weights))),
                    selected_cashflow_replica=replica_available and mismatch <= 1e-10,
                    face_l1_mismatch_per_liability_face=mismatch,
                    net_parallel_convexity=float(ta**2@weights-tl**2@shares),
                    net_key_dv01=net_key.tolist(), funding_surplus=surplus0,
                    net_parallel_dv01=(ta@weights-tl@shares)*base_liability*BP)
        for shape in SHAPES:
            sa, sl = m.shape(ta, shape), m.shape(tl, shape)
            slope = float((tl*sl)@shares-(ta*sa)@weights)*base_liability
            for shock in m.shocks:
                shift = shock*BP
                asset_pv = price(ta, face, ra+shift*sa)
                liability_pv = price(tl, m.amounts, rl+shift*sl)
                surplus = asset_pv-liability_pv
                linear = surplus0+slope*shift
                report["observations"].append(dict(strategy=strategy, shape=shape, shock_bp=float(shock),
                    asset_pv=asset_pv, liability_pv=liability_pv, surplus=surplus,
                    surplus_pvbp=surplus/base_liability/BP, linear_pvbp=linear/base_liability/BP,
                    remainder_pvbp=(surplus-linear)/base_liability/BP))
    return report


def table(result):
    print(f"Initial liability PV {result['liability_pv0']:.6f}")
    print("Cash-flow replica available:", result["cashflow_replica_available"],
          "| Holdout interval (years):", result["holdout_years"])
    for name, position in result["positions"].items():
        print(f"{name:10} {position['status']:16} rank {position['rank']}/{position['constraints']}", end="")
        if position["status"] == "matched":
            print(f"  gross {position['gross_pv_weight']:.4f}  net parallel DV01 {position['net_parallel_dv01']:+.6g}"
                  f"  cash-flow replica {position['selected_cashflow_replica']}")
        else:
            print()
    print("\nSurplus in basis points of initial liability PV")
    print(f"{'shape':14} {'rate bp':>8}" + "".join(f"{name:>15}" for name in STRATEGIES))
    by_case = {(r["strategy"],r["shape"],r["shock_bp"]):r["surplus_pvbp"] for r in result["observations"]}
    for shape in SHAPES:
        for bp in result["input"]["shock_bp"]:
            cells = [by_case.get((s,shape,bp)) for s in STRATEGIES]
            print(f"{shape:14} {bp:8g}" + "".join(
                f"{v:15.6f}" if v is not None else f"{'unavailable':>15}" for v in cells))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path, help="input JSON; output is JSON on stdout")
    parser.add_argument("--table", action="store_true", help="print a side-by-side comparison")
    args = parser.parse_args()
    try:
        result = run(json.loads(args.case.read_text(encoding="utf8")))
        if args.table:
            table(result)
        else:
            print(json.dumps(result, indent=2, allow_nan=False))
    except (OSError, ValueError, OverflowError, np.linalg.LinAlgError) as err:
        parser.exit(2, f"curve_hedge: {err}\n")


if __name__ == "__main__":
    main()
