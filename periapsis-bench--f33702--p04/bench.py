"""Reproduce Periapsis Bench. All input angles are in radians."""
import argparse
import csv
import json
import math
from pathlib import Path
from statistics import median
import sys
import mpmath as mp

from oracle import metrics, reference, residual_sign_audit
from solver import solve


METHODS = ("mean", "cubic", "bisect", "loose")
TOLERANCES = (1e-10, 1e-14, 1e-18)


def cases():
    for k in (4, 8, 16, 24, 32, 40, 48, 53):
        delta = 2.0 ** -k
        for q in (0.01, 0.1, 1, 10, 100):
            yield "grid", k, q, 1 - delta, q * delta ** 1.5
    for e in (0.0, 0.5, 0.9):
        for M in (0.0, 1e-8, -1e-8, 0.1, -0.1, math.pi):
            yield "control", "", "", e, M
    for e in (1 - 2.0 ** -32, math.nextafter(1.0, 0)):
        for M in (-math.pi, math.nextafter(math.pi, 0), -1e-19, 0., 1e-40):
            yield "boundary", "", "", e, M


def measure(e, M, method, ref, tolerance=1e-14):
    result = solve(e, M, method, tolerance=tolerance)
    return dict(method=method, tolerance=tolerance if method == "loose" else "",
                E=result.E, evaluations=result.evaluations,
                bisections=result.bisections, status=result.status,
                **metrics(e, M, result.E, ref))


def inputs(e, M):
    return dict(e=e, M=M, e_hex=e.hex(), M_hex=M.hex())


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def summary(rows):
    grid = [r for r in rows if r["group"] == "grid"]
    by_method = {m: [r for r in grid if r["method"] == m] for m in METHODS}
    work = {m: [65 if r["status"] == "limit" else r["evaluations"] for r in selected]
            for m, selected in by_method.items()}
    medians = {m: median(values) for m, values in work.items()}
    qualified = [r for r in by_method["loose"] if r["status"] != "limit" and
                 r["ref_residual"] <= 1e-14 and r["angle_error"] > 1e-6]
    witness = max(qualified, key=lambda r: r["angle_error"], default=None)
    return dict(grid_cases=len(by_method["mean"]),
                median_evaluations=medians,
                limits={m: sum(r["status"] == "limit" for r in selected)
                        for m, selected in by_method.items()},
                H1=medians["cubic"] < medians["mean"],
                cubic_slower=sum(c > n for c, n in zip(work["cubic"], work["mean"])),
                cubic_tied=sum(c == n for c, n in zip(work["cubic"], work["mean"])),
                H2=bool(qualified), H2_witnesses=len(qualified), worst_witness=witness,
                max_angle_error_rad={m:max(r["angle_error"] for r in selected)
                                     for m, selected in by_method.items()},
                max_position_error_a={m:max(r["position_error"] for r in selected)
                                      for m, selected in by_method.items()})


def study(folder):
    rows, sensitivity = [], []
    for group, k, q, e, M in cases():
        ref = reference(e, M)
        base = dict(group=group, k=k, q=q, **inputs(e, M), E_reference=mp.nstr(ref, 55))
        for method in METHODS:
            rows.append(dict(**base, **measure(e, M, method, ref)))
        if group == "grid":
            for tol in TOLERANCES:
                sensitivity.append(dict(**base, **measure(e, M, "loose", ref, tol)))
    folder.mkdir(parents=True, exist_ok=True)
    write_csv(folder / "runs.csv", rows)
    write_csv(folder / "sensitivity.csv", sensitivity)
    report = summary(rows)
    report["sensitivity"] = {}
    for tol in TOLERANCES:
        selected = [r for r in sensitivity if r["tolerance"] == tol]
        report["sensitivity"][str(tol)] = dict(
            large_angle_small_residual=sum(r["angle_error"] > 1e-6 and
                                          r["ref_residual"] <= tol and
                                          r["status"] != "limit" for r in selected),
            max_angle_error_rad=max(r["angle_error"] for r in selected))
    report["environment"] = dict(python=sys.version.split()[0], mpmath=mp.__version__,
                                 float_mantissa_bits=sys.float_info.mant_dig, oracle_min_dps=90,
                                 oracle_extra_dps="max(0, ceil(-2 log10(abs(M)))) for nonzero M")
    (folder / "summary.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def number(text):
    try:
        return float.fromhex(text) if "0x" in text.lower() else float(text)
    except ValueError as error:
        raise argparse.ArgumentTypeError("expected decimal or hexadecimal float") from error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("case", help="compare four methods on one input")
    one.add_argument("eccentricity", type=number)
    one.add_argument("mean_anomaly", type=number)
    one.add_argument("--tolerance", type=number, default=1e-14)
    audit = sub.add_parser("sign", help="audit the binary64 sign at a trial iterate")
    audit.add_argument("eccentricity", type=number)
    audit.add_argument("mean_anomaly", type=number)
    audit.add_argument("trial_E", type=number)
    sweep = sub.add_parser("study", help="run the frozen grid, controls and sensitivity")
    sweep.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "study":
        print(json.dumps(study(args.out), indent=2))
        return
    e, M = args.eccentricity, args.mean_anomaly
    try:
        if args.command == "sign":
            print(json.dumps(residual_sign_audit(e, M, args.trial_E), indent=2))
            return
        solve(e, M, "mean", tolerance=args.tolerance)  # validate before oracle solve
        ref = reference(e, M)
        print(json.dumps(dict(**inputs(e, M), E_reference=mp.nstr(ref, 55),
                              results=[measure(e, M, method, ref, args.tolerance)
                                       for method in METHODS]), indent=2))
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
