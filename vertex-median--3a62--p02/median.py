"""Compare weighted planar geometric medians; Python 3.9+, standard library."""
import argparse
import csv
import json
import math
import sys
from audit import end_audit
from pathlib import Path


def number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("coordinates and weights must be JSON numbers")
    value = float(value)
    if not math.isfinite(value):
        raise ValueError("coordinates and weights must be finite")
    return value


def vector(value, length):
    if not isinstance(value, (list, tuple)) or len(value) != length:
        raise ValueError(f"expected a row of {length} numbers")
    return tuple(number(n) for n in value)


class Cloud:
    def __init__(self, data):
        if not isinstance(data, dict) or not isinstance(data.get("points"), list) or not data["points"]:
            raise ValueError("provide a nonempty points array of [x,y,weight] rows")
        rows = [vector(row, 3) for row in data["points"]]
        if any(w <= 0 for x, y, w in rows):
            raise ValueError("every weight must be positive")
        self.start = vector(data.get("start", rows[0][:2]), 2)
        self.original_rows = rows
        highest = max(w for x, y, w in rows)
        total = math.fsum(w / highest for x, y, w in rows)
        self.sites = [(x, y, (w / highest) / total) for x, y, w in rows]
        if any(w == 0 for x, y, w in self.sites):
            raise ValueError("weight ratio exceeds floating-point range")
        xs, ys, _ = zip(*rows)
        self.scale = max(max(xs) - min(xs), max(ys) - min(ys))
        if not math.isfinite(self.scale):
            raise ValueError("coordinate span exceeds floating-point range; rescale units")
        # The unit for a single distinct site is arbitrary, but must be positive.
        self.unit = self.scale or 1.0
        self.origin = tuple(frame_origin([*axis, start]) for axis, start in zip((xs, ys), self.start))
        self.local_sites = [(x - self.origin[0], y - self.origin[1], w) for x, y, w in self.sites]


def frame_origin(values):
    if min(values) <= 0 <= max(values):
        return 0.0
    anchor = values[0]
    for value in values:
        offset = value-anchor
        if not math.isfinite(offset) or math.fsum((value,-anchor,-offset)) != 0:
            return 0.0
    return anchor


def snapshot(sites, point, origin=(0.0, 0.0)):
    # Accurate differences at a two-component position (origin, offset).
    terms = []
    for px, py, w in sites:
        dx = math.fsum((px, -origin[0], -point[0]))
        dy = math.fsum((py, -origin[1], -point[1]))
        terms.append((dx, dy, w, math.hypot(dx, dy)))
    if any(not math.isfinite(d) for dx, dy, w, d in terms):
        raise ValueError("distance exceeds floating-point range; rescale units")
    force = (math.fsum(w * (dx/d) for dx, dy, w, d in terms if d),
             math.fsum(w * (dy/d) for dx, dy, w, d in terms if d))
    mass = math.fsum(w for _, _, w, d in terms if not d)
    size = math.hypot(*force)
    residual = max(0.0, size - mass)
    shrink = residual / size if size else 0.0
    # -shrink * force is a minimum-norm subgradient of the original objective.
    support_gap = max(shrink * (force[0]*dx + force[1]*dy) for dx, dy, w, d in terms)
    cost = math.fsum(w*d for _, _, w, d in terms)
    gap = min(cost, max(0.0, support_gap))
    return terms, shrink, dict(objective=cost, lower=cost-gap, gap=gap,
                               residual=residual, site_mass=mass, force_norm=size)


def update(sites, point, terms, shrink, method, radius):
    if method == "modified":
        if not shrink:
            return point
        active = [(p, d) for p, (_, _, _, d) in zip(sites, terms) if d]
    else:
        shrink = 1.0
        active = [(p, max(d, radius)) for p, (_, _, _, d) in zip(sites, terms)]
    # Scaling the inverse distances avoids overflow near a site.
    shortest = min(d for p, d in active)
    factors = [p[2]*(shortest/d) for p, d in active]
    total = math.fsum(factors)
    if total == 0:
        raise ValueError("reweighting underflowed; rescale data or weight ratios")
    weights = [v/total for v in factors]
    target = tuple(math.fsum(q*p[j] for q, (p, _) in zip(weights, active)) for j in (0, 1))
    if shrink == 1.0:
        return target
    return tuple((1-shrink)*a + shrink*b for a, b in zip(point, target))


def smooth_diagnostics(terms, radius):
    grad = [math.fsum(t[2] * (t[j]/max(t[3], radius)) for t in terms) for j in (0, 1)]
    def smoothed(d):
        return d if d >= radius else 0.5 * (d * (d/radius) + radius)
    return math.hypot(*grad), math.fsum(w*smoothed(d) for _, _, w, d in terms)


def solve(cloud, method="modified", epsilon=1e-4, tolerance=1e-8, budget=256, stop="budget", audit=False):
    if method not in ("modified", "smooth") or stop not in ("budget", "certificate", "world-certificate"):
        raise ValueError("unknown method or stop mode")
    if not math.isfinite(epsilon) or epsilon <= 0 or not math.isfinite(tolerance) or tolerance <= 0:
        raise ValueError("epsilon and tolerance must be positive and finite")
    if isinstance(budget, bool) or not isinstance(budget, int) or budget < 0:
        raise ValueError("budget must be a nonnegative integer")
    radius = cloud.unit * epsilon
    if method == "smooth" and (not math.isfinite(radius) or radius <= 0):
        raise ValueError("smoothing radius is outside floating-point range")
    point = tuple(s-o for s,o in zip(cloud.start,cloud.origin))
    rows = []
    first_native = first_cert = first_world = None
    for k in range(budget+1):
        terms, shrink, info = snapshot(cloud.sites, point, cloud.origin)
        native, objective = (smooth_diagnostics(terms, radius) if method == "smooth"
                             else (info["residual"], info["objective"]))
        relative = info["gap"] / cloud.unit
        world = tuple(o+v for o,v in zip(cloud.origin,point))
        rounding = tuple(math.fsum((a,-o,-v)) for a,o,v in zip(world,cloud.origin,point))
        world_info = snapshot(cloud.sites, world)[2] if any(rounding) else info
        row = dict(step=k, x=world[0], y=world[1], **info, gap_over_scale=relative,
                   native_residual=native, native_objective=objective,
                   origin_x=cloud.origin[0], origin_y=cloud.origin[1],
                   offset_x=point[0], offset_y=point[1], world_objective=world_info["objective"],
                   world_lower=world_info["lower"], world_gap_over_scale=world_info["gap"]/cloud.unit,
                   world_residual=world_info["residual"], world_rounding_distance=math.hypot(*rounding))
        if not all(math.isfinite(v) for v in row.values()):
            raise ValueError("diagnostics exceed floating-point range; rescale units")
        rows.append(row)
        if native <= tolerance and first_native is None:
            first_native = k
        if relative <= tolerance and first_cert is None:
            first_cert = k
        if row["world_gap_over_scale"] <= tolerance and first_world is None:
            first_world = k
        if ((stop == "certificate" and first_cert is not None) or
                (stop == "world-certificate" and first_world is not None)):
            reason = stop
            break
        if k == budget:
            reason = "budget"
            break
        nxt = update(cloud.local_sites, point, terms, shrink, method, radius)
        if nxt == point:
            reason = "fixed_point" if native <= tolerance else "numerical_stall"
            break
        point = nxt
    summary = dict(method=method, scale=cloud.scale, epsilon_over_scale=epsilon if method=="smooth" else None,
                   budget=budget, tolerance=tolerance, termination=reason, first_certificate=first_cert,
                   origin=list(cloud.origin), first_world_certificate=first_world,
                   first_native=first_native, final=rows[-1])
    summary["world_precision"] = dict(ulp_x=math.ulp(world[0]), ulp_y=math.ulp(world[1]),
                                      x_hex=world[0].hex(), y_hex=world[1].hex())
    if audit:
        summary["audit"] = end_audit(cloud, point, world, tolerance)
    return summary, rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="JSON with points [[x,y,w],...] and optional start [x,y]")
    parser.add_argument("--method", choices=["modified","smooth","both"], default="both")
    parser.add_argument("--epsilon", type=float, default=1e-4, help="smoothed radius divided by coordinate span")
    parser.add_argument("--tol", type=float, default=1e-8, help="dimensionless threshold")
    parser.add_argument("--budget", type=int, default=256)
    parser.add_argument("--stop", choices=["budget","certificate","world-certificate"], default="budget")
    parser.add_argument("--audit", action="store_true", help="bound terminal gaps using exact rational arithmetic")
    parser.add_argument("--trace", type=Path, help="write a combined per-iterate CSV")
    args = parser.parse_args(argv)
    try:
        cloud = Cloud(json.loads(args.input.read_text(encoding="utf-8")))
        methods = ("modified","smooth") if args.method == "both" else (args.method,)
        results = [solve(cloud, m, args.epsilon, args.tol, args.budget, args.stop, args.audit) for m in methods]
        if args.trace:
            if args.trace.resolve() == args.input.resolve():
                raise ValueError("trace destination must differ from input")
            with args.trace.open("w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=["method", *results[0][1][0]])
                writer.writeheader()
                for result, rows in results:
                    writer.writerows(dict(method=result["method"], **r) for r in rows)
        print(json.dumps([result for result, _ in results], indent=2, allow_nan=False))
        return 0
    except (OSError, ValueError, OverflowError) as e:
        print(f"median: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
