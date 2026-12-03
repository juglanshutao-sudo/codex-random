"""Nested tanh–sinh quadrature and an equal-cost open-midpoint control."""
import argparse
import csv
from dataclasses import asdict, dataclass
import json
import math
import sys

from reference import analytic_reference


FAMILIES = ("right-power", "left-power", "right-log", "left-log", "constant",
            "polynomial", "peak")
METHODS = ("rounded", "distance")


@dataclass(frozen=True)
class Case:
    family: str = "right-power"
    alpha: float = 0.5
    center: float = 0.47913
    width: float = 1e-12

    def __post_init__(self):
        if self.family not in FAMILIES:
            raise ValueError("未知函数族")
        if not 0 <= self.alpha < 1:
            raise ValueError("alpha 需要在 [0,1) 内")
        if not 0 < self.center < 1 or not 1e-15 <= self.width <= 1:
            raise ValueError("center 需要在 (0,1) 内，width 需要在 [1e-15,1] 内")

    def value(self, x, *, side=0, d=None):
        """side > 0 means the nearest endpoint is 1. d=None uses rounded x."""
        if self.family in ("constant", "polynomial", "peak"):
            if self.family == "constant":
                return 1.0
            if self.family == "polynomial":
                return x * (1-x)
            offset = x-self.center
            if d is not None:
                if side < 0:
                    offset = d-self.center
                else:
                    # fsum also keeps the rounding residual of 1-c when c < 1/2.
                    offset = math.fsum((1.0, -self.center, -d))
            return self.width / (offset**2 + self.width**2)
        right = self.family.startswith("right")
        if d is None:
            arg = 1-x if right else x
        else:
            near = (side >= 0) == right
            arg = d if near else 1-d
        if self.family.endswith("power"):
            return arg ** (-self.alpha)
        if d is not None and not near:
            return -math.log1p(-d)
        return -math.log(arg)

    def reference_bounds(self):
        return analytic_reference(self.family, self.alpha, self.center, self.width)

    def reference(self):
        return self.reference_bounds().value()

    def tail_mass(self, d):
        """Closed-form mass in [0,d] and [1-d,1]; all functions nonnegative."""
        if self.family.endswith("power"):
            beta = 1-self.alpha
            return (d**beta - math.expm1(beta * math.log1p(-d))) / beta
        if self.family.endswith("log"):
            return d*(1-math.log(d)) + (d+(1-d)*math.log1p(-d))
        if self.family == "constant":
            return 2*d
        if self.family == "polynomial":
            return d*d*(1 - (2/3)*d)
        w, c = self.width, self.center
        left = math.atan2(w*d, w*w + c*(c-d))
        right = math.atan2(w*d, w*w + (1-c)*(1-c-d))
        return left + right


@dataclass(frozen=True)
class Grid:
    cutoff: float = 5.0
    initial: int = 4
    levels: int = 9
    budget: int = 5000
    tol: float = 1e-10

    def __post_init__(self):
        if not 0.5 <= self.cutoff <= 6:
            raise ValueError("cutoff 需要在 [0.5,6] 内")
        if not 1 <= self.initial <= 65536 or not 1 <= self.levels <= 18:
            raise ValueError("initial 需要在 [1,65536] 内，levels 需要在 [1,18] 内")
        if not 1 <= self.budget <= 250000:
            raise ValueError("budget 需要在 [1,250000] 内")
        if not math.isfinite(self.tol) or self.tol <= 0:
            raise ValueError("tol 需要是正的有限绝对容差")


def node(t):
    q = math.exp(-abs(math.pi*math.sinh(t)))
    d = q/(1+q)
    x = d if t < 0 else 1-d
    return x, d, math.pi*math.cosh(t)*d*(1-d)


def midpoint(case, n):
    return math.fsum(case.value((i+0.5)/n) for i in range(n))/n


def sample_grid(case, grid, method, mid_cache):
    """Reuse every even-index sample; charge only actual integrand calls."""
    previous = []
    rows = []
    oracle = case.reference_bounds()
    reference = oracle.value()
    tail = case.tail_mass(node(grid.cutoff)[1])
    for level in range(grid.levels):
        m = grid.initial << level
        # Left half and center always evaluate, even for the rounded method.
        if m+1 > grid.budget or (method == "distance" and 2*m+1 > grid.budget):
            return rows, "budget"
        step = grid.cutoff/m
        # Estimate node cost before evaluating any level that exceeds the cap.
        nodes = [node(grid.cutoff*(k/m)) for k in range(-m, m+1)]
        saturated = sum(x == 0 or x == 1 for x, _, _ in nodes)
        skipped = saturated if method == "rounded" else 0
        calls = len(nodes)-skipped
        if calls > grid.budget:
            return rows, "budget"
        values = []
        for i, (x, d, weight) in enumerate(nodes):
            if level and i % 2 == 0:
                value = previous[i//2]
            elif method == "rounded" and (x == 0 or x == 1):
                value = 0.0
            else:
                value = weight * case.value(x, side=i-m,
                                            d=d if method == "distance" else None)
            values.append(value)
        estimate = step*math.fsum([values[0]/2, *values[1:-1], values[-1]/2])
        delta = abs(estimate-rows[-1]["estimate"]) if rows else None
        errors = oracle.error(estimate, grid.tol)
        delta_stop = delta is not None and delta <= grid.tol
        false_stop = False
        if delta_stop:
            false_stop = None if errors["target"] is None else not errors["target"]
        if calls not in mid_cache:
            mid_cache[calls] = midpoint(case, calls)
        mid = mid_cache[calls]
        rows.append(dict(method=method, level=level, half_intervals=m, step=step,
                         nodes=len(nodes), rounded=saturated, skipped=skipped,
                         new_calls=calls-(rows[-1]["calls"] if rows else 0), calls=calls,
                         estimate=estimate, reference=reference, **errors,
                         delta=delta, tail_mass=tail, midpoint=mid,
                         midpoint_error=oracle.error(mid, grid.tol)["abs_error"],
                         delta_stop=delta_stop, false_stop=false_stop))
        previous = values
    return rows, "levels"


def experiment(case, grid):
    rows, status, mid_cache = [], {}, {}
    for method in METHODS:
        records, ended = sample_grid(case, grid, method, mid_cache)
        rows.extend(records)
        first_target = next((r["level"] for r in records if r["target"]), None)
        first_stop = next((r for r in records if r["delta_stop"]), None)
        status[method] = dict(ended=ended, levels_completed=len(records),
                              first_target=first_target,
                              unresolved_levels=[r["level"] for r in records if r["target"] is None],
                              first_delta_stop=first_stop["level"] if first_stop else None,
                              false_at_first_stop=first_stop["false_stop"] if first_stop else None)
    return dict(case=asdict(case), grid=asdict(grid), reference=case.reference(),
                reference_kind="atan_interval" if case.family=="peak" else "exact_rational",
                status=status, rows=rows)


def write_table(result):
    grid = result["grid"]
    print(f'{result["case"]["family"]}   reference={result["reference"]:.17g}   '
          f'L={grid["cutoff"]}   tol={grid["tol"]:.2g}   budget={grid["budget"]}')
    print(f'analytic omitted tail={Case(**result["case"]).tail_mass(node(grid["cutoff"])[1]):.6e}')
    print("method    lvl  calls round skip  estimate               abs.error    delta        midpoint.err  target  stop")
    for r in result["rows"]:
        delta = "   —    " if r["delta"] is None else f'{r["delta"]:.2e}'
        stop = "FALSE" if r["false_stop"] else ("yes" if r["delta_stop"] else "·")
        if r["false_stop"] is None:
            stop = "unknown"
        target = {True:"yes", False:"no", None:"unknown"}[r["target"]]
        print(f'{r["method"]:8} {r["level"]:3} {r["calls"]:6} {r["rounded"]:4} {r["skipped"]:4}'
              f'  {r["estimate"]:21.15g}  {r["abs_error"]:.3e}  {delta:>8}  '
              f'{r["midpoint_error"]:.3e}  {target:7} {stop}')
    for method, status in result["status"].items():
        print(f'{method}: ended={status["ended"]}, first_target={status["first_target"]}, '
              f'first_delta_stop={status["first_delta_stop"]}, '
              f'false_at_first_stop={status["false_at_first_stop"]}, unresolved_levels={status["unresolved_levels"]}')


def main():
    parser = argparse.ArgumentParser(description="端点余量：同一双指数网格的 binary64 误差账本")
    parser.add_argument("--family", choices=FAMILIES, default="right-power")
    parser.add_argument("--alpha", type=float, default=Case.alpha)
    parser.add_argument("--center", type=float, default=Case.center)
    parser.add_argument("--width", type=float, default=Case.width)
    parser.add_argument("--cutoff", type=float, default=Grid.cutoff)
    parser.add_argument("--initial", type=int, default=Grid.initial)
    parser.add_argument("--levels", type=int, default=Grid.levels)
    parser.add_argument("--budget", type=int, default=Grid.budget)
    parser.add_argument("--tol", type=float, default=Grid.tol)
    parser.add_argument("--format", choices=("table", "json", "csv"), default="table")
    args = parser.parse_args()
    try:
        case = Case(args.family, args.alpha, args.center, args.width)
        grid = Grid(args.cutoff, args.initial, args.levels, args.budget, args.tol)
        result = experiment(case, grid)
    except ValueError as exc:
        parser.error(str(exc))
    if args.format == "json":
        print(json.dumps(result, indent=2, allow_nan=False))
    elif args.format == "csv":
        # Explicit schema also makes an empty (budget-exhausted) CSV readable.
        fields = ("method level half_intervals step nodes rounded skipped new_calls calls "
                  "estimate reference abs_error error_lower error_upper delta tail_mass midpoint midpoint_error "
                  "target delta_stop false_stop").split()
        writer = csv.DictWriter(sys.stdout, fieldnames=fields)
        writer.writeheader()
        for row in result["rows"]:
            writer.writerow({k: ("unknown" if v is None and k in ("target","false_stop") else v)
                             for k,v in row.items()})
    else:
        write_table(result)


if __name__ == "__main__":
    main()
