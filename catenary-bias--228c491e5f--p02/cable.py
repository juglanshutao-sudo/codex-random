"""Level-span sag and horizontal tension under two load conventions, SI units."""
import argparse
import csv
import json
import math
import sys
import tempfile
from pathlib import Path


def positive(value, name):
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be finite and positive (use representable SI scales)")
    return value


def sag_ratio(x):
    """s/L = sinh(x/2)^2 / x, x = wL/(2H)."""
    if x < 1e-4:
        return (x / 4) * (1 + (x * x / 12) * (1 + x * x / 30))
    if x > 600:
        log_ratio = x - math.log(4 * x)
        return math.exp(log_ratio) if log_ratio < math.log(sys.float_info.max) else math.inf
    return (math.sinh(x / 2) ** 2) / x


def shape_for_ratio(ratio):
    positive(ratio, "sag/span")
    # The power series gives r >= x/4. x=1024 already exceeds binary64 sag/span.
    lo, hi = 0.0, min(4 * ratio, 1024.0)
    for _ in range(72):
        mid = lo + (hi - lo) * 0.5
        if mid in (lo, hi):
            break
        if sag_ratio(mid) < ratio:
            lo = mid
        else:
            hi = mid
    return hi


def forward(span, weight, force):
    scale = positive(span * weight / 2, "wL/2")
    x = positive(scale / force, "shape")
    return positive(span * sag_ratio(x), "predicted sag")


def infer(span, weight, sag, error):
    scale = positive(span * weight / 2, "wL/2")
    ratio = positive(sag / span, "sag/span")
    x = shape_for_ratio(ratio)
    force = positive(scale / x, "nominal horizontal tension")
    parabola = positive((scale / 4) / ratio, "parabolic horizontal tension")

    def tension(reading):
        if reading <= 0:
            return None
        return positive(scale / shape_for_ratio(reading / span), "endpoint tension")

    low, high = sag - error, sag + error
    upper, lower = tension(low), tension(high)
    up_err = None if upper is None else (upper - force) / force
    down_err = (lower - force) / force
    # A relative error around the nominal solution; the study separately exports truth.
    return dict(span_m=span, weight_N_per_m=weight, sag_m=sag, read_error_m=error,
                sag_ratio=ratio, exact_H_N=force, parabola_H_N=parabola,
                sag_low_m=low, sag_high_m=high, H_at_low_sag_N=upper, H_at_high_sag_N=lower,
                interval_status="unbounded_above" if upper is None else "bounded",
                low_sag_rel=up_err, high_sag_rel=down_err,
                measurement_worst_rel=None if upper is None else max(abs(up_err), abs(down_err)),
                model_bias_rel=(parabola - force) / force)


def study_case(span, weight, ratio, resolution):
    # Prepare a known-force specimen at this design ratio, then measure its forward sag.
    force = (span * weight / 2) / shape_for_ratio(ratio)
    sag = forward(span, weight, force)
    row = infer(span, weight, sag, span * resolution)
    # Force-controlled negative control under a load uniform on the horizontal projection.
    projected_sag = (weight * span**2) / (8 * force)
    projected_est = (weight * span**2) / (8 * projected_sag)
    model_delta = row["parabola_H_N"] - force
    low_delta = row["H_at_low_sag_N"] - force
    high_delta = row["H_at_high_sag_N"] - force
    worst = max(abs(low_delta), abs(high_delta)) / force
    return dict(design_ratio=ratio, resolution_ratio=resolution, true_H_N=force, **row,
                exact_abs_error_N=abs(row["exact_H_N"] - force), model_abs_error_N=abs(model_delta),
                model_abs_rel=abs(model_delta) / force, low_sag_error_N=low_delta,
                high_sag_error_N=high_delta, worst_rel_to_truth=worst,
                difference=abs(model_delta) / force - worst, projected_sag_m=projected_sag,
                projected_H_N=projected_est, projected_control_rel=(projected_est - force) / force)


def write_table(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def crossings_for(series, span, weight, error):
    roots = []
    for index, left in enumerate(series):
        right = left
        lo = hi = left["design_ratio"]
        if left["difference"] != 0:
            if index + 1 == len(series):
                continue
            right = series[index + 1]
            # A zero at the right endpoint is emitted when it becomes the left sample.
            if right["difference"] == 0 or (left["difference"] > 0) == (right["difference"] > 0):
                continue
            hi = right["design_ratio"]
            for _ in range(40):
                mid = (lo + hi) / 2
                value = study_case(span, weight, mid, error)["difference"]
                if value != 0 and (value > 0) == (left["difference"] > 0):
                    lo = mid
                else:
                    hi = mid
        roots.append(dict(span_m=span, resolution_ratio=error, grid_lo=left["design_ratio"],
                          grid_hi=right["design_ratio"], difference_lo=left["difference"],
                          difference_hi=right["difference"], root=(lo + hi) / 2,
                          refined_lo=lo, refined_hi=hi))
    return roots


def study(out):
    if out.exists():
        raise ValueError(f"output directory already exists: {out} (choose a fresh path)")
    weight = 12.0
    rows, roots, tests = [], [], []
    for span in (10.0, 100.0, 275.0):
        for error in (.0001, .0005, .001, .002):
            series = [study_case(span, weight, k / 1000, error) for k in range(5, 301)]
            rows.extend(series)
            roots.extend(crossings_for(series, span, weight, error))
            if error == .001:
                for k in (25, 40, 100, 180):
                    row = series[k - 5]
                    expected = -1 if k < 100 else 1
                    tests.append(dict(span_m=span, design_ratio=k / 1000,
                                      model_abs_rel=row["model_abs_rel"],
                                      worst_read_rel=row["worst_rel_to_truth"],
                                      signed_difference=row["difference"], expected_sign=expected,
                                      supported=expected * row["difference"] > 0))
    spreads = {}
    for error in (.0001, .0005, .001, .002):
        matches = [r["root"] for r in roots if r["resolution_ratio"] == error]
        spreads[str(error)] = max(matches) - min(matches) if len(matches) == 3 else None
    summary = dict(n_cases=len(rows), joint_hypothesis_supported=all(t["supported"] for t in tests),
                   nominal_resolution=.001, cross_span_root_spreads=spreads, n_crossings=len(roots),
                   max_closure_rel=max(r["exact_abs_error_N"] / r["true_H_N"] for r in rows),
                   max_projected_control_rel=max(abs(r["projected_control_rel"]) for r in rows))
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        stage = Path(temp) / "data"
        stage.mkdir()
        write_table(stage / "sweep.csv", rows)
        write_table(stage / "crossings.csv", roots)
        write_table(stage / "hypothesis.csv", tests)
        (stage / "summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")
        stage.rename(out)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="mode", required=True)
    f = subs.add_parser("forward", help="predict sag from a known horizontal force")
    i = subs.add_parser("infer", help="infer horizontal force from sag and absolute error")
    for command in (f, i):
        command.add_argument("--span", type=float, required=True, help="level span in m")
        command.add_argument("--weight", type=float, required=True, help="weight per actual cable metre, N/m")
    f.add_argument("--force", type=float, required=True, help="horizontal tension in N")
    i.add_argument("--sag", type=float, required=True, help="midspan sag in m")
    i.add_argument("--error", type=float, default=0, help="symmetric absolute reading uncertainty in m")
    s = subs.add_parser("study", help="reproduce the full preregistered sweep")
    s.add_argument("--out", type=Path, required=True, help="new output directory")
    args = parser.parse_args()
    try:
        if args.mode == "study":
            data = study(args.out)
        else:
            for name in ("span", "weight"):
                positive(getattr(args, name), name)
            if args.mode == "forward":
                positive(args.force, "force")
                data = dict(span_m=args.span, weight_N_per_m=args.weight, true_H_N=args.force,
                            sag_m=forward(args.span, args.weight, args.force))
            else:
                positive(args.sag, "sag")
                if args.error < 0 or not math.isfinite(args.error):
                    raise ValueError("error must be finite and nonnegative")
                data = infer(args.span, args.weight, args.sag, args.error)
        print(json.dumps(data, indent=2, allow_nan=False))
    except (ArithmeticError, OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
