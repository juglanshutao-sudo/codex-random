"""Measure the effect of exact power-basis perturbations on monic real polynomials."""
import argparse
import csv
from decimal import Decimal, localcontext, ROUND_CEILING
from fractions import Fraction
import gzip
import json
import math
from pathlib import Path
import statistics

import sympy as sp

X = sp.Symbol("x")
Q = sp.Rational


def rational(value):
    if not isinstance(value, (str, int)) or isinstance(value, bool):
        raise ValueError("supply exact integers or quoted fractions/decimals")
    return Q(Fraction(value))


def polynomial(coeffs):
    return sp.Poly.from_list(list(reversed(coeffs)), X, domain=sp.QQ)


def scientific(value):
    return str(sp.N(value, 14))


def upper_decimal(value):
    """A portable decimal upper bound for a nonnegative rational."""
    with localcontext() as ctx:
        ctx.prec = 14
        ctx.rounding = ROUND_CEILING
        return str(Decimal(int(value.p)) / Decimal(int(value.q)))


def interval_records(poly, tol):
    return [{"lo": str(a), "hi": str(b), "multiplicity": int(count)}
            for (a, b), count in poly.intervals(eps=tol)]


def trace_path(base, change):
    """Isolate all parameters on [0,1] where degree-preserving roots collide."""
    t = sp.Symbol("t")
    disc = sp.Poly(sp.discriminant(base.as_expr() + t*change.as_expr(), X), t, domain=sp.QQ)
    result = {"discriminant_ascending": list(map(str, reversed(disc.all_coeffs()))),
              "events": [], "regions": []}
    if disc.is_zero:
        return {**result, "branch_identity": "persistent_multiple"}
    # Distinct isolators may share an endpoint, including a rational root
    # isolated as a single point. Tighten until each open parameter region
    # admits a strictly interior rational witness. Positive separation of
    # finitely many distinct events and non-event boundaries ensures termination.
    tolerance = Q(1, 2**48)
    while True:
        events = disc.intervals(inf=0, sup=1, eps=tolerance)
        bands = [box for box, _ in events]
        if not bands or bands[0] != (0, 0):
            bands.insert(0, (Q(0), Q(0)))
        if bands[-1] != (1, 1):
            bands.append((Q(1), Q(1)))
        if all(left[1] < right[0] for left, right in zip(bands, bands[1:])):
            break
        tolerance *= tolerance
    result["events"] = [{"lo":str(lo), "hi":str(hi), "order":int(order)}
                         for (lo,hi), order in events]
    for (_,last), (first,_) in zip(bands,bands[1:]):
        witness = (last+first)/2
        value = disc.eval(witness)
        assert value != 0
        result["regions"].append({"sample_t":str(witness), "sign":int(sp.sign(value)),
                                  "real_roots":base.degree() if value > 0 else base.degree()-2})
    result["branch_identity"] = "collision_on_path" if events else "certified_order"
    return result


def brief(result):
    """A human-readable view of the same case, with exact event intervals."""
    path = result["path"]
    print(f"Endpoint: {result['status']}; distinct real roots = {result['distinct_real']}")
    print(f"Closest starting roots: {result['nearest_start_spacing']} apart")
    print(f"Path: {path['branch_identity']}")
    for event in path["events"]:
        print(f"  collision t in [{event['lo']}, {event['hi']}], discriminant order {event['order']}")
    for region in path["regions"]:
        print(f"  t = {region['sample_t']}: {region['real_roots']} distinct real roots")
    if result["pairs"]:
        print(f"Endpoint comparisons ({result['comparison_scope']}):")
        for pair in result["pairs"]:
            print(f"  root {pair['root']}: predicted {scientific(Q(pair['predicted_shift']))}, "
                  f"observed {pair['motion_midpoint']}, relative error <= {pair['relative_error_upper']}"
                  if pair["relative_error_upper"] is not None else
                  f"  root {pair['root']}: predicted {pair['predicted_shift']}, "
                  f"observed {pair['motion_midpoint']}, relative bound undefined")


def compare(roots, delta):
    """Inputs and all decision-making comparisons use rational arithmetic."""
    n = len(roots)
    if n not in (2, 3) or len(delta) != n:
        raise ValueError("give 2 or 3 real roots and one delta per non-leading coefficient")
    roots = sorted(roots)
    base = sp.Poly(sp.prod(X-r for r in roots), X, domain=sp.QQ)
    change = polynomial(delta)
    perturbed = base + change
    derivative = base.diff()
    predictions = {r: -change.eval(r)/derivative.eval(r)
                   for r in roots if derivative.eval(r)}
    tol = min([Q(1, 10**50)] + [abs(d)/10**25 for d in predictions.values() if d])
    intervals = interval_records(perturbed, tol)
    distinct = len(intervals)
    nreal = sum(row["multiplicity"] for row in intervals)
    discriminant = sp.discriminant(perturbed.as_expr(), X)
    sign = sp.sign(discriminant)
    # Over the reals a quadratic/cubic's nonzero discriminant determines its spectrum.
    if sign > 0:
        assert distinct == n and nreal == n
    elif sign < 0:
        assert distinct == n - 2 and nreal == n - 2
    else:
        assert distinct < n and nreal == n
    simple_start = len(set(roots)) == n
    status = ("multiple_start" if not simple_start else
              "complex_pair" if nreal < n else
              "merged" if distinct < n else "rank_paired")
    actual_coeffs = list(reversed(base.all_coeffs()))
    max_coeff = max(map(abs, actual_coeffs))
    result = {"roots": list(map(str, roots)), "coeffs_ascending": list(map(str, actual_coeffs)),
              "delta_ascending": list(map(str, delta)), "discriminant": str(discriminant),
              "nearest_start_spacing": str(min(b-a for a,b in zip(roots,roots[1:]))),
              "status": status, "distinct_real": distinct, "real_with_multiplicity": nreal,
              "perturbation_linf_relative": scientific(max(map(abs, delta)) / max_coeff),
              "isolation_tolerance": str(tol), "intervals": intervals, "pairs": []}
    path = trace_path(base, change)
    result["path"] = path
    result["comparison_scope"] = ("unpaired" if status != "rank_paired" else
                                  "continuous_simple_branches" if path["branch_identity"] == "certified_order"
                                  else "endpoint_order_only")
    if status == "rank_paired":
        for r, endpoint in zip(roots, intervals):
            lo, hi = Q(endpoint["lo"])-r, Q(endpoint["hi"])-r
            predicted = predictions[r]
            displacement = (lo+hi)/2
            max_error = max(abs(predicted-lo), abs(predicted-hi))
            min_motion = min(abs(lo), abs(hi)) if lo*hi > 0 else Q(0)
            error_ratio = max_error/min_motion if min_motion else None
            result["pairs"].append({"root": str(r), "predicted_shift": str(predicted),
                                    "motion_midpoint": scientific(displacement),
                                    "error_upper": upper_decimal(max_error),
                                    "relative_error_upper": upper_decimal(error_ratio) if error_ratio is not None else None,
                                    "under_one_percent": bool(error_ratio < Q(1,100)) if error_ratio is not None else None,
                                    "beats_no_motion": bool(max_error < min_motion)})
    return result


def grid():
    for degree in (2, 3):
        for exponent in (2, 8, 16, 24):
            h = Q(1, 2**exponent)
            roots = [1-h, 1+h] + ([Q(3)] if degree == 3 else [])
            power = sp.Poly(sp.prod(X-r for r in roots), X)
            directions = {"constant": [1, 0], "tilt": [0, 1],
                          "component": list(map(abs, reversed(power.all_coeffs()[1:])))}
            for name, direction in directions.items():
                vector = direction + [0]*(degree-len(direction))
                for tau in (Q(1,16384), Q(1,16), Q(1,2), Q(1), Q(2), Q(8)):
                    for sign in (-1, 1):
                        yield {"degree": degree, "gap_exponent": exponent, "direction": name,
                               "tau": str(tau), "sign": sign}, roots, [sign*tau*h*h*v for v in vector]


def multiplicity_cases():
    for m in (2, 3):
        for k in (12,24,36,48):
            delta = [-Q(1,2**k)] + [Q(0)]*(m-1)
            result = compare([Q(1)]*m, delta)
            right = result["intervals"][-1]
            shift = (Q(right["lo"])+Q(right["hi"]))/2 - 1
            yield {"degree": m, "exponent": k, "positive_shift": scientific(shift), **result}


def encode(rows):
    return "".join(json.dumps(row, separators=(",",":"), ensure_ascii=False)+"\n" for row in rows).encode()


def study(out):
    out.mkdir(parents=True, exist_ok=True)
    cases = [{**labels, **compare(roots, delta)} for labels, roots, delta in grid()]
    repeated = list(multiplicity_cases())
    (out/"cases.jsonl.gz").write_bytes(gzip.compress(encode(cases), mtime=0))
    (out/"multiplicity.jsonl").write_bytes(encode(repeated))
    small = [row for row in cases if row["tau"] == "1/16384"]
    small_pairs = [p for row in small for p in row["pairs"]]
    h1 = all(r["status"] == "rank_paired" for r in small) and all(
        p["under_one_percent"] and p["beats_no_motion"] for p in small_pairs)
    h2cases = [r for r in cases if r["degree"] == 2 and r["direction"] == "constant" and r["sign"] == 1]
    expected = lambda tau: "rank_paired" if tau < 1 else "merged" if tau == 1 else "complex_pair"
    h2 = all(r["status"] == expected(Q(r["tau"])) for r in h2cases)
    slopes = {}
    for m in (2,3):
        block = [r for r in repeated if r["degree"] == m]
        slopes[m] = [math.log2(float(b["positive_shift"])/float(a["positive_shift"]))/(a["exponent"]-b["exponent"])
                     for a,b in zip(block,block[1:])]
    h3 = all(abs(v-1/m) < 1e-8 for m, values in slopes.items() for v in values)
    summary = {"samples": len(cases), "repeated_samples": len(repeated), "H1": bool(h1),
               "H1_cases": len(small), "H1_rank_pairs":len(small_pairs),
               "H1_worst_bound": max(float(p["relative_error_upper"]) for p in small_pairs),
               "H2": h2, "H2_cases":len(h2cases), "H3":h3, "measured_slopes":slopes,
               "counts":{s: sum(r["status"] == s for r in cases)
                         for s in ("rank_paired","merged","complex_pair")}}
    with (out/"regimes.csv").open("w",newline="") as f:
        w = csv.writer(f)
        w.writerow(["tau","cases","rank_paired","merged","complex_pair","paired_roots","median_rel_error_upper","max_rel_error_upper"])
        for tau in sorted({r["tau"] for r in cases},key=Q):
            group = [r for r in cases if r["tau"] == tau]
            values = [float(p["relative_error_upper"]) for r in group for p in r["pairs"] if p["relative_error_upper"] is not None]
            w.writerow([tau,len(group),*[sum(r["status"]==s for r in group) for s in ("rank_paired","merged","complex_pair")],
                        len(values),statistics.median(values),max(values)])
    summary["path_identity_counts"] = {
        name: sum(r["path"]["branch_identity"] == name for r in cases)
        for name in ("certified_order", "collision_on_path", "persistent_multiple")}
    summary["rank_pairs_with_unresolved_branch"] = sum(
        len(r["pairs"]) for r in cases if r["comparison_scope"]=="endpoint_order_only")
    (out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(json.dumps(summary,indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmd = parser.add_subparsers(dest="command", required=True)
    single = cmd.add_parser("case",help="inspect one JSON file with exact roots and ascending coefficient changes")
    single.add_argument("file", type=Path)
    single.add_argument("--brief",action="store_true",help="show displacement and collision witnesses in terminal form")
    full = cmd.add_parser("study",help="reproduce the predetermined grid and reference intervals")
    full.add_argument("--out",required=True,type=Path)
    args = parser.parse_args()
    if args.command == "study":
        study(args.out)
    else:
        try:
            data = json.loads(args.file.read_text())
            if not isinstance(data, dict) or not all(isinstance(data.get(k), list) for k in ("roots","delta")):
                raise ValueError("expected object containing roots and delta arrays")
            result = compare(list(map(rational,data["roots"])),list(map(rational,data["delta"])))
            if args.brief:
                brief(result)
            else:
                print(json.dumps(result,indent=2))
        except (OSError,ValueError,TypeError,ZeroDivisionError) as e:
            parser.exit(2,f"case error: {e}\n")


if __name__ == "__main__":
    main()
