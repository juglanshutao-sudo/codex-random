"""Offline counterflow effectiveness experiment. Python standard library."""
import argparse
import csv
import json
import math
import sys
from decimal import Decimal as D, localcontext
from pathlib import Path


METHODS = ("direct", "numerator", "threshold", "stable")
NTUS = (0.1, 0.3, 1.0, 3.0, 10.0)
CUTOFF = 1e-6
HOT_IN, COLD_IN, HOT_CAPACITY = 80.0, 20.0, 1500.0


def validate(n, c):
    if not (math.isfinite(n) and n >= 0 and 0 <= c <= 1):
        raise ValueError("需要有限 NTU ≥ 0，且 0 ≤ Cr ≤ 1")


def reference(n, c, digits=80):
    """Decimal textbook quotient with exact binary64 inputs and cancellation guard."""
    validate(n, c)
    N, C = map(D.from_float, (n, c))
    with localcontext() as ctx:
        ctx.prec = digits
        if n == 0:
            return D(0)
        if c == 1:
            return N / (1 + N)
        x = N * (1 - C)
        # Extremely small custom inputs need more than 80 working digits for 1-exp(-x).
        ctx.prec = max(digits, digits - x.adjusted())
        f = (-N * (1 - C)).exp()
        value = (1 - f) / (1 - C * f)
        ctx.prec = digits
        return +value


def evaluate(n, c):
    validate(n, c)
    balanced = n / (1 + n)
    if c == 1:
        return dict.fromkeys(METHODS, balanced)
    d = 1 - c
    x = n * d
    f = math.exp(-x)
    a = -math.expm1(-x)
    direct_denom = 1 - c*f
    # At subnormal x, forming n*d can lose most bits. The relative correction
    # to a/x = 1 is smaller than binary64 precision throughout this branch.
    if x < sys.float_info.min:
        stable = n / (1 + c*n)
    else:
        stable = a / (d + c*a)
    return dict(direct=(1-f)/direct_denom, numerator=a/direct_denom,
                threshold=balanced if d <= CUTOFF else stable, stable=stable)


def thermal(e, c):
    span = HOT_IN - COLD_IN
    duty = HOT_CAPACITY * span * e
    hot_out = HOT_IN - e*span
    cold_out = COLD_IN + c*e*span
    # Limit c=0 corresponds to infinite cold capacity. Q_c is then not
    # reconstructible from a finite capacity times a measured temperature change.
    residual = None if c == 0 else HOT_CAPACITY*((HOT_IN-hot_out) - (cold_out-COLD_IN)/c)
    return {"duty_W": duty, "hot_out_C": hot_out, "cold_out_C": cold_out,
            "hot_drop_K": e*span, "cold_rise_K": c*e*span,
            "hot_change_lost": e*span > 0 and hot_out == HOT_IN,
            "cold_change_lost": c*e*span > 0 and cold_out == COLD_IN,
            "energy_residual_W": residual}


def observations(n, c, group="point", k=None):
    ref = reference(n, c)
    with localcontext() as ctx:
        ctx.prec = 80
        for name, value in evaluate(n, c).items():
            err = abs(D.from_float(value) - ref)
            yield dict(group=group, k=k, ntu=n, cr=c, cr_hex=c.hex(),
                       method=name, epsilon=value, reference=str(ref),
                       abs_error=f"{err:.16E}", rel_error=f"{err/ref:.16E}" if ref else None,
                       **thermal(value, c))


def grid():
    for n in NTUS:
        for k in range(4, 53):
            yield from observations(n, 1.0 - 2.0**-k, "primary", k)
        for name, c in (("last_float", math.nextafter(1., 0.)),
                        ("equal", 1.), ("zero_ratio", 0.)):
            yield from observations(n, c, name)
    for c in (0., 0.5, 1.):
        yield from observations(0., c, "zero_ntu")


def worst_case(rows):
    worst = max(rows, key=lambda row: D(row["abs_error"]))
    case = {key: worst[key] for key in ("group", "ntu", "k", "cr_hex", "epsilon", "reference",
                                        "abs_error", "rel_error", "duty_W", "energy_residual_W")}
    case["reference_duty_W"] = float(D(worst["reference"]) * D(90000))
    return case


def summarize(rows):
    result = {}
    for method in METHODS:
        sample = [r for r in rows if r["method"] == method and r["group"] == "primary"]
        all_cases = [r for r in rows if r["method"] == method]
        boundaries = [r for r in all_cases if r["group"] != "primary"]
        upward = []
        for n in NTUS:
            values = [r["epsilon"] for r in sample if r["ntu"] == n]
            upward.extend(v - u for u, v in zip(values, values[1:]) if v > u)
        result[method] = dict(worst=worst_case(sample), all_worst=worst_case(all_cases),
                              boundary_worst=worst_case(boundaries),
                              outside_unit_interval=sum(not 0 <= r["epsilon"] <= 1 for r in sample),
                              increasing_steps=len(upward), neighbor_pairs=5*48,
                              largest_upward_step=max(upward, default=0),
                              max_abs_energy_residual_W=max(abs(r["energy_residual_W"]) for r in sample))
    return {"primary_points": sum(r["group"] == "primary" and r["method"] == "stable" for r in rows),
            "total_points": len(rows) // len(METHODS), "total_rows": len(rows), "methods": result,
            "direct_above_1e-4": D(result["direct"]["worst"]["abs_error"]) > D("1e-4"),
            "stable_below_1e-14": D(result["stable"]["worst"]["abs_error"]) < D("1e-14")}


def save(out):
    rows = list(grid())
    out.mkdir(parents=True, exist_ok=True)
    with (out / "sweep.csv").open("w", newline="", encoding="utf8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    summary = summarize(rows)
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf8")
    return summary


def main():
    parser = argparse.ArgumentParser(description="逆流换热器有效度的浮点误差实验")
    commands = parser.add_subparsers(dest="command", required=True)
    point = commands.add_parser("point", help="复核单个输入")
    point.add_argument("--ntu", required=True, type=float)
    point.add_argument("--cr", required=True, type=float)
    scan = commands.add_parser("sweep", help="重建预注册网格和边界对照")
    scan.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    try:
        value = list(observations(args.ntu, args.cr)) if args.command == "point" else save(args.out)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False))


if __name__ == "__main__":
    main()
