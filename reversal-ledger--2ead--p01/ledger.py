"""Exact identification for finite, independent two-threshold relays."""
import argparse
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import combinations, combinations_with_replacement
import json
from pathlib import Path


def scalar(value):
    if not isinstance(value, (int, str, float)) or isinstance(value, bool):
        raise ValueError("weights, saturation and measurements must be finite numbers")
    return Fraction(str(value))


def number(q):
    if q is None:
        return None
    return int(q) if q.denominator == 1 else str(q)


def difference(a, b):
    return None if a is None or b is None else a - b


def validate_grid(grid):
    if not isinstance(grid, list) or len(grid) < 2 or any(type(x) is not int for x in grid):
        raise ValueError("grid needs at least two integer levels")
    if grid != sorted(set(grid)):
        raise ValueError("grid must be strictly increasing")


def step_truth(grid, weights, drive):
    """Generate synthetic measurements by switching each relay on field motion."""
    previous = grid[-1]
    state = {c: 1 for c in weights}
    output = []
    for field in drive:
        for lo, hi in weights:
            if field < previous and field <= lo:
                state[lo, hi] = -1
            elif field > previous and field >= hi:
                state[lo, hi] = 1
        output.append(sum((w * state[c] for c, w in weights.items()), Fraction()))
        previous = field
    return output


def training(grid, weights):
    return {(r, h): step_truth(grid, weights, [r, h])[-1]
            for r, h in combinations_with_replacement(grid, 2)}


def read_case(case):
    grid = case["grid"]
    validate_grid(grid)
    if ("weights" in case) == ("observations" in case):
        raise ValueError("choose exactly one of weights and observations")
    domain = set(combinations(grid, 2))
    weights = None
    if "weights" in case:
        weights = {}
        for lo, hi, w in case["weights"]:
            if type(lo) is not int or type(hi) is not int or (lo, hi) not in domain or (lo, hi) in weights:
                raise ValueError("invalid or repeated weight cell")
            weights[lo, hi] = scalar(w)
        if any(w < 0 for w in weights.values()):
            raise ValueError("synthetic truth requires nonnegative masses")
        saturation = sum(weights.values(), Fraction())
        obs = training(grid, weights)
    else:
        saturation = scalar(case["saturation"])
        if saturation < 0:
            raise ValueError("saturation must be nonnegative")
        obs = {}
        for r, h, y in case["observations"]:
            if type(r) is not int or type(h) is not int or r not in grid or h not in grid or h < r or (r, h) in obs:
                raise ValueError("invalid or repeated reversal observation")
            obs[r, h] = scalar(y)
    for r, h, delta in case.get("perturb", []):
        if (r, h) not in obs:
            raise ValueError("cannot perturb an absent observation")
        obs[r, h] += scalar(delta)
    for r, h in case.get("drop", []):
        if (r, h) not in obs:
            raise ValueError("cannot delete an absent observation")
        del obs[r, h]
    for (r, h), y in obs.items():
        if (h == grid[-1] and y != saturation) or (h == grid[0] and y != -saturation):
            raise ValueError("endpoint observation conflicts with saturation calibration")
    paths = case["paths"]
    if not isinstance(paths, dict) or not paths:
        raise ValueError("paths must name at least one drive")
    for name, drive in paths.items():
        if not isinstance(drive, list) or not drive or any(type(x) is not int or x not in grid for x in drive):
            raise ValueError(f"invalid path {name}: use a nonempty list of grid levels")
    return grid, saturation, weights, obs, paths


def coefficients(grid, i, j):
    # Index arithmetic works for nonuniform grid spacing. Fold h<r onto the measured diagonal.
    terms = Counter()
    for a, b, sign in ((i, j-1, 1), (i+1, j-1, -1), (i, j, -1), (i+1, j, 1)):
        point = grid[a], grid[max(a, b)]
        terms[point] += sign
    return {k: v for k, v in terms.items() if v}


def evaluate(terms, tails):
    missing = [list(k) for k, coefficient in sorted(terms.items()) if coefficient and k not in tails]
    if missing:
        return None, missing
    return sum((c * tails[k] for k, c in terms.items() if c), Fraction()), []


def is_down(cell, history):
    """Read the latest threshold contact backwards, independently of the truth engine."""
    lo, hi = cell
    for x in reversed(history):
        if x <= lo:
            return True
        if x >= hi:
            return False
    return False


def nonnegative_envelope(forms, tails, saturation):
    """Exact feasible interval for one unmeasured tail, with nonnegative relay masses."""
    absent = set().union(*(set(row) for row in forms.values())) - tails.keys()
    if saturation == 0:
        if any(tails.values()):
            return {"status": "infeasible"}, None
        return {"status": "zero_saturation"}, lambda terms: [Fraction(), Fraction()]
    if len(absent) > 1:
        return {"status": "multiple_missing_tails", "count": len(absent)}, None
    if not absent:
        feasible = all(evaluate(row, tails)[0] >= 0 for row in forms.values())
        return {"status": "complete" if feasible else "infeasible"}, None
    point = absent.pop()
    expanded = {**tails, point: Fraction()}
    low, high = Fraction(), saturation
    for terms in forms.values():
        intercept = evaluate(terms, expanded)[0]
        slope = terms.get(point, 0)
        if slope > 0:
            low = max(low, -intercept / slope)
        elif slope < 0:
            high = min(high, -intercept / slope)
        elif intercept < 0:
            return {"status": "infeasible"}, None
    if low > high:
        return {"status": "infeasible"}, None
    def interval(terms):
        intercept = evaluate(terms, expanded)[0]
        slope = terms.get(point, 0)
        return sorted([intercept + slope * low, intercept + slope * high])
    return {"status": "bounded", "point": list(point), "tail_interval": [number(low), number(high)]}, interval


def analyze(case, nonnegative=False):
    grid, sat, truth, obs, paths = read_case(case)
    tails = {key: (sat - y) / 2 for key, y in obs.items()}
    tails.update({(r, grid[-1]): Fraction() for r in grid})
    tails[grid[0], grid[0]] = sat
    by_field = defaultdict(list)
    for (_, h), y in obs.items():
        by_field[h].append(y)
    baseline = {h: sum(ys, Fraction()) / len(ys) for h, ys in by_field.items()}

    forms = {(grid[i], grid[j]): coefficients(grid, i, j)
             for i, j in combinations(range(len(grid)), 2)}
    envelope, interval = nonnegative_envelope(forms, tails, sat) if nonnegative else (None, None)
    cells = []
    estimates = []
    errors = []
    for cell, terms in forms.items():
        estimate, missing = evaluate(terms, tails)
        target = truth.get(cell, Fraction()) if truth is not None else None
        error = difference(estimate, target)
        if estimate is not None:
            estimates.append(estimate)
        if error is not None:
            errors.append(abs(error))
        cells.append(dict(lo=cell[0], hi=cell[1], estimate=number(estimate), truth=number(target),
                          error=number(error), needs=missing))
        if interval:
            cells[-1]["nonnegative_range"] = list(map(number, interval(terms)))
    scores = []
    for name, drive in paths.items():
        targets = step_truth(grid, truth, drive) if truth is not None else [None]*len(drive)
        for t, (field, target) in enumerate(zip(drive, targets)):
            down = Counter()
            for cell, terms in forms.items():
                if is_down(cell, drive[:t+1]):
                    down.update(terms)
            off_mass, missing = evaluate(down, tails)
            y = None if off_mass is None else sat - 2 * off_mass
            mean = baseline.get(field)
            scores.append(dict(path=name, step=t, field=field, truth=number(target), predicted=number(y),
                               baseline=number(mean), error=number(difference(y, target)),
                               baseline_error=number(difference(mean, target)), needs=missing))
            if interval:
                low, high = interval(down)
                scores[-1]["nonnegative_range"] = [number(sat - 2 * high), number(sat - 2 * low)]
    paired = [s for s in scores if s["error"] is not None and s["baseline_error"] is not None]

    def max_pair_error(key):
        return number(max((abs(scalar(s[key])) for s in paired), default=None))

    complete = len(cells) == len(estimates)
    metrics = dict(known_cells=len(estimates), total_cells=len(cells),
                   known_weight_l1=number(sum(errors)) if errors else None,
                   full_weight_l1=number(sum(errors)) if truth is not None and complete else None,
                   known_negative_mass=number(sum(w for w in estimates if w < 0)),
                   full_negative_mass=number(sum(w for w in estimates if w < 0)) if complete else None,
                   predicted_steps=sum(s["predicted"] is not None for s in scores), total_steps=len(scores),
                   paired_steps=len(paired), paired_max_error=max_pair_error("error"),
                   paired_baseline_max_error=max_pair_error("baseline_error"))
    return dict(**({"nonnegative_envelope": envelope} if nonnegative else {}), grid=grid, saturation=number(sat), observations=[[r,h,number(y)] for (r,h),y in sorted(obs.items())],
                cells=cells, steps=scores, metrics=metrics)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="JSON weight or observation case")
    parser.add_argument("--output", type=Path, help="optional JSON result file")
    parser.add_argument("--nonnegative", action="store_true", help="also bound a single missing tail using nonnegative relay mass constraints")
    args = parser.parse_args()
    try:
        case = json.loads(args.input.read_text(encoding="utf-8"), parse_float=str)
        report = json.dumps(analyze(case, args.nonnegative), indent=2, ensure_ascii=False) + "\n"
        if args.output:
            args.output.write_text(report, encoding="utf-8")
        else:
            print(report, end="")
    except (OSError, TypeError, KeyError, ValueError, ZeroDivisionError) as exc:
        parser.exit(2, f"invalid experiment: {exc}\n")


if __name__ == "__main__":
    main()
