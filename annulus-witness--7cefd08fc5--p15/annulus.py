"""Minimum sampled annular width on a closed box. Python standard library."""
import argparse
import csv
import heapq
import json
import math
from decimal import Decimal, InvalidOperation
from pathlib import Path


def number(raw):
    try:
        value = Decimal(raw.strip())
    except (InvalidOperation, AttributeError, TypeError, ValueError):
        raise ValueError(f"invalid decimal {raw!r}") from None
    if not value.is_finite() or abs(value.as_tuple().exponent) > 60 or len(value.as_tuple().digits) > 80:
        raise ValueError(f"expected finite decimal with <=80 digits and exponent in [-60,60]: {raw!r}")
    return value


def read_points(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, strict=True)
        if reader.fieldnames is None or sorted(reader.fieldnames) != ["id", "x", "y"]:
            raise ValueError("expected CSV header id,x,y")
        rows, seen = [], set()
        for row in reader:
            label = (row["id"] or "").strip()
            if None in row or not label or label in seen:
                raise ValueError(f"row {reader.line_num}: expected unique id and three fields")
            try:
                rows.append((label, number(row["x"]), number(row["y"])))
            except ValueError as e:
                raise ValueError(f"row {reader.line_num}: {e}") from e
            seen.add(label)
        if not rows:
            raise ValueError("at least one hit required")
        return rows


def as_ticks(value, digits):
    sign, coefficients, exp = value.as_tuple()
    n = int("".join(map(str, coefficients))) * 10 ** (digits + exp)
    return -n if sign else n


def format_ticks(ticks, digits):
    whole, part = divmod(abs(ticks), 10**digits)
    fractional = str(part).zfill(digits).rstrip("0")
    return ("-" if ticks < 0 else "") + str(whole) + ("." + fractional if fractional else "")


def ceil_root(n):
    root = math.isqrt(n)
    return root + (root*root != n)


def squared_radii(points, center):
    x, y = center
    return [(a-x)**2 + (b-y)**2 for _, a, b in points]


def enclosing_width(squared):
    lo, hi = min(squared), max(squared)
    return 0 if lo == hi else ceil_root(hi) - math.isqrt(lo)


def bound(points, box):
    xmin, xmax, ymin, ymax = box
    largest_near, smallest_far = 0, None
    for _, x, y in points:
        dx, dy = max(xmin-x, 0, x-xmax), max(ymin-y, 0, y-ymax)
        near = dx*dx + dy*dy
        dx, dy = max(abs(x-xmin), abs(x-xmax)), max(abs(y-ymin), abs(y-ymax))
        far = dx*dx + dy*dy
        largest_near = max(largest_near, near)
        smallest_far = far if smallest_far is None else min(smallest_far, far)
    return max(0, math.isqrt(largest_near) - ceil_root(smallest_far))


def midpoint(box):
    return ((box[0]+box[1])//2, (box[2]+box[3])//2)


def split(box):
    a,b,c,d = box
    x,y = midpoint(box)
    if b-a >= d-c and b-a >= 2:
        return ((a,x,c,d), (x,b,c,d))
    if d-c >= 2:
        return ((a,b,c,y), (a,b,y,d))
    return ()


def optimize(points, box, tolerance, budget):
    a,b,c,d = box
    candidates = [(a,c),(a,d),(b,c),(b,d),midpoint(box)]
    upper, best = min((enclosing_width(squared_radii(points, p)), p) for p in candidates)
    queue = [(bound(points, box), box)]
    used = 0
    while True:
        lower = min(upper, queue[0][0]) if queue else upper
        if upper - lower <= tolerance:
            reason = "tolerance"
            break
        if used >= budget:
            reason = "budget"
            break
        local_lower, rect = queue[0]
        children = split(rect)
        if not children:
            reason = "arithmetic_resolution"
            break
        heapq.heappop(queue)
        used += 1
        for child in children:
            p = midpoint(child)
            feasible = enclosing_width(squared_radii(points, p))
            if feasible < upper:
                upper, best = feasible, p
            local_bound = max(local_lower, bound(points, child))
            if local_bound < upper:
                heapq.heappush(queue, (local_bound, child))
    return lower, upper, best, reason, used


def measure(rows, domain, tolerance, budget, unit):
    if domain[0] > domain[1] or domain[2] > domain[3]:
        raise ValueError("reversed center box")
    if tolerance < 0 or budget < 0:
        raise ValueError("tolerance and budget must be nonnegative")
    values = [tolerance, *domain, *(v for _, x, y in rows for v in (x,y))]
    digits = max(0, max(-v.as_tuple().exponent for v in values)) + 12
    def fmt(t):
        return format_ticks(t, digits)
    points = [(label, as_ticks(x,digits), as_ticks(y,digits)) for label,x,y in rows]
    box = tuple(as_ticks(v,digits) for v in domain)
    low, high, best, reason, used = optimize(points, box, as_ticks(tolerance,digits), budget)
    radii = squared_radii(points, best)
    rmin, rmax = min(radii), max(radii)
    audit = []
    for (label,x,y), r in zip(points,radii):
        audit.append({"id":label, "x":fmt(x), "y":fmt(y),
                      "radius_lower":fmt(math.isqrt(r)), "radius_upper":fmt(ceil_root(r)),
                      "inner":r == rmin, "outer":r == rmax})
    return {"unit":unit, "sample_count":len(rows), "box":[fmt(t) for t in box],
            "center":[fmt(t) for t in best], "inner_radius":[fmt(math.isqrt(rmin)), fmt(ceil_root(rmin))],
            "outer_radius":[fmt(math.isqrt(rmax)), fmt(ceil_root(rmax))],
            "inner_contacts":[r["id"] for r in audit if r["inner"]],
            "outer_contacts":[r["id"] for r in audit if r["outer"]],
            "width_lower":fmt(low),"width_upper":fmt(high),"gap":fmt(high-low),
            "tolerance":fmt(as_ticks(tolerance,digits)), "termination":reason,
            "splits":used, "budget":budget, "arithmetic_tick":fmt(1)}, audit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv",type=Path,help="UTF-8 file with columns id,x,y")
    parser.add_argument("--box",nargs=4,required=True,metavar=("XMIN","XMAX","YMIN","YMAX"))
    parser.add_argument("--tol", required=True, help="absolute optimization gap in input length units")
    parser.add_argument("--unit",required=True,help="length unit shared by every coordinate and threshold")
    parser.add_argument("--budget",type=int,default=50000,help="maximum number of rectangle splits")
    parser.add_argument("--audit",type=Path,help="write a per-hit radius and contact table")
    args = parser.parse_args()
    try:
        if args.audit and (args.audit.resolve() == args.csv.resolve()
                           or (args.audit.exists() and args.csv.samefile(args.audit))):
            raise ValueError("audit path would overwrite input")
        rows = read_points(args.csv)
        result, audit = measure(rows, list(map(number,args.box)), number(args.tol),
                                args.budget, args.unit)
        if args.audit:
            with args.audit.open("w", encoding="utf-8", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=list(audit[0]), lineterminator="\n")
                writer.writeheader()
                writer.writerows(audit)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (ValueError, OSError, csv.Error) as e:
        parser.error(str(e))

if __name__ == "__main__":
    main()
