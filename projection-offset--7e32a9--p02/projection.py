"""Compare cyclic projections to Dykstra on 2D linear inequalities."""
import argparse
from dataclasses import dataclass
from itertools import combinations
import json
import math
from pathlib import Path
import sys


@dataclass(frozen=True)
class Halfspace:
    """Normalized inequality a*x + b*y <= c."""

    a: float
    b: float
    c: float

    def __post_init__(self):
        if any(isinstance(value, bool) or not isinstance(value, (int, float))
               or not math.isfinite(value) for value in (self.a, self.b, self.c)):
            raise ValueError("halfspace coefficients must be finite numbers")
        norm = math.hypot(self.a, self.b)
        if norm == 0 or not math.isfinite(norm):
            raise ValueError("halfspace normal must have finite nonzero norm")
        for name in ("a", "b", "c"):
            normalized = getattr(self, name) / norm
            if not math.isfinite(normalized):
                raise ValueError("halfspace is outside the supported numeric range")
            object.__setattr__(self, name, normalized)

    def residual(self, point):
        x, y = point
        return math.fsum((self.a * x, self.b * y, -self.c))

    def foot(self, point):
        x, y = point
        offset = self.residual(point)
        return x - offset * self.a, y - offset * self.b


def violation(point, constraints):
    return max((0.0, *(plane.residual(point) for plane in constraints)))


def exact_point(target, constraints, *, feasibility_tol=1e-10):
    """Enumerate intended analytic active sets with binary64 arithmetic."""
    if violation(target, constraints) == 0:
        return target
    candidates = [plane.foot(target) for plane in constraints]
    for first, second in combinations(constraints, 2):
        det = first.a * second.b - first.b * second.a
        if det == 0:
            continue
        x = (first.c * second.b - first.b * second.c) / det
        y = (first.a * second.c - first.c * second.a) / det
        if math.isfinite(x) and math.isfinite(y):
            candidates.append((x, y))
    feasible = (point for point in candidates if violation(point, constraints) <= feasibility_tol)
    return min(feasible, key=lambda point: math.dist(point, target), default=None)


def project(target, constraints, method, *, sweeps=250, tolerance=1e-8):
    """Record one row per complete sweep, plus the initial state."""
    if method not in {"cyclic", "dykstra"}:
        raise ValueError("unknown method")
    if sweeps < 1 or not math.isfinite(tolerance) or tolerance <= 0:
        raise ValueError("use a positive sweep budget and a finite positive tolerance")
    corrected = method == "dykstra"
    multipliers = [0.0] * len(constraints)
    x, y = target
    rows = []
    status = "budget_exhausted"
    for sweep in range(sweeps + 1):
        point = x, y
        objective = 0.5 * math.dist(target, point) ** 2
        residual = violation(point, constraints)
        row = dict(sweep=sweep, point=point, objective=objective, violation=residual)
        if corrected:
            # q = A^T lambda. For lambda >= 0 this gives a dual lower bound
            # even when the primal iterate has yet to satisfy all inequalities.
            qx = math.fsum(lam * p.a for lam, p in zip(multipliers, constraints))
            qy = math.fsum(lam * p.b for lam, p in zip(multipliers, constraints))
            dual = math.fsum(lam * p.residual(target) for lam, p in zip(multipliers, constraints))
            dual -= 0.5 * (qx * qx + qy * qy)
            stationarity = math.hypot(x - target[0] + qx, y - target[1] + qy)
            complementarity = math.fsum(abs(lam * p.residual(point))
                                        for lam, p in zip(multipliers, constraints))
            row.update(dual_lower_bound=dual, certificate_gap=abs(objective - dual),
                       stationarity=stationarity, complementarity=complementarity)
        rows.append(row)
        if residual <= tolerance:
            if not corrected:
                status = "feasible"
                break
            if max(stationarity, complementarity, row["certificate_gap"]) <= tolerance:
                status = "kkt_tolerance_met"
                break
        if sweep == sweeps:
            break
        for i, plane in enumerate(constraints):
            old = multipliers[i]
            updated = max(0.0, old + plane.residual((x, y)))
            step = updated - old
            x -= step * plane.a
            y -= step * plane.b
            if corrected:
                multipliers[i] = updated
    return dict(method=method, point=rows[-1]["point"], status=status, trace=rows)


def compare(target, constraints, *, sweeps=250, tolerance=1e-8):
    reference = exact_point(target, constraints)
    runs = [project(target, constraints, method, sweeps=sweeps, tolerance=tolerance)
            for method in ("cyclic", "dykstra")]
    for run in runs:
        run["reference_point_error"] = None if reference is None else math.dist(run["point"], reference)
        run["objective_difference"] = (
            None if reference is None
            else run["trace"][-1]["objective"] - 0.5 * math.dist(target, reference) ** 2
        )
    return dict(target=target, constraints=[[p.a, p.b, p.c] for p in constraints],
                parameters=dict(sweeps=sweeps, tolerance=tolerance), reference=reference, runs=runs)


def fixtures():
    """Angles are radians. Both methods see exactly the same stored order."""
    yield "hand", (-2, -1), [Halfspace(-1, 0, 0), Halfspace(-1, -1, 0)]
    for angle in (0.17, 0.8, 1.6, 2.9, 4.8):
        cosine, sine = math.cos(angle), math.sin(angle)
        def turn(x, y):
            return cosine * x - sine * y, sine * x + cosine * y
        shift = (0.35, -0.6)
        target = tuple(a + b for a, b in zip(turn(-2, -1), shift))
        constraints = []
        for a, b in ((-1, 0), (-1, -1), (0, -1)):
            x, y = turn(a, b)
            # The last boundary has slack at the solution.
            offset = x * shift[0] + y * shift[1] + (2 if b == -1 and a == 0 else 0)
            constraints.append(Halfspace(x, y, offset))
        yield f"rotate-{angle}-forward", target, constraints
        yield f"rotate-{angle}-reverse", target, constraints[::-1]
    for degrees in (5, 1, 0.1):
        angle = math.radians(degrees)
        yield f"narrow-{degrees}", (-2, -1), [
            Halfspace(-1, 0, 0), Halfspace(-math.cos(angle), -math.sin(angle), 0)
        ]
    yield "inconsistent", (0, 0), [Halfspace(1, 0, 0), Halfspace(-1, 0, -1)]


def experiment(sweeps, tolerance):
    reports = [
        dict(case=name, **compare(target, constraints, sweeps=sweeps, tolerance=tolerance))
        for name, target, constraints in fixtures()
    ]
    well_conditioned = [row for row in reports if row["case"].startswith(("hand", "rotate"))]
    corrected_success = sum(row["runs"][1]["reference_point_error"] <= 1e-6
                            and row["runs"][1]["trace"][-1]["violation"] <= 1e-8
                            for row in well_conditioned)
    plain_counterexamples = sum(row["runs"][0]["reference_point_error"] >= 0.1
                                and row["runs"][0]["trace"][-1]["violation"] <= 1e-8
                                for row in well_conditioned)
    if (sweeps, tolerance) != (250, 1e-8):
        finding = "nonregistered_parameters"
    elif corrected_success == len(well_conditioned) and plain_counterexamples > 0:
        finding = "supported_within_registered_cases"
    else:
        finding = "refuted_within_registered_cases"
    return dict(finding=finding, well_conditioned=len(well_conditioned),
                dykstra_successes=corrected_success, cyclic_counterexamples=plain_counterexamples,
                cases=reports)


def load_problem(source):
    raw = sys.stdin.read() if source == "-" else Path(source).read_text(encoding="utf-8")
    payload = json.loads(raw)
    target = payload["target"]
    constraints = payload["constraints"]
    if not isinstance(target, list) or len(target) != 2 or any(
        isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value)
        for value in target
    ):
        raise ValueError("target must be a pair of finite numbers")
    if not isinstance(constraints, list) or any(not isinstance(row, list) for row in constraints):
        raise ValueError("constraints must be a list of coefficient triples")
    return tuple(target), [Halfspace(*row) for row in constraints]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    solve = modes.add_parser("solve", help="read a JSON problem from a path or stdin (-)")
    solve.add_argument("source")
    benchmark = modes.add_parser("benchmark", help="run the deterministic fixture study")
    for mode in (solve, benchmark):
        mode.add_argument("--sweeps", type=int, default=250)
        mode.add_argument("--tolerance", type=float, default=1e-8)
    args = parser.parse_args()
    try:
        if args.mode == "solve":
            target, constraints = load_problem(args.source)
            result = compare(target, constraints, sweeps=args.sweeps, tolerance=args.tolerance)
        else:
            result = experiment(args.sweeps, args.tolerance)
        print(json.dumps(result, allow_nan=False, separators=(",", ":")))
    except (TypeError, KeyError, ValueError, OSError, OverflowError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
