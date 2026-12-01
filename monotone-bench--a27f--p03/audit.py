"""Audit the published RMS values and test two explicitly post-hoc endpoint challenges."""
import argparse
import csv
import json
import math
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

import numpy as np
from scipy.integrate import quad

from bench import write_csv
from study import JITTERS, KNOT_COUNTS, SEEDS, TRUTHS, fits, knots, rms


def quadrature_audit(csv_path):
    """Use QUADPACK with the same known breakpoints and adaptive subdivisions."""
    audited = []
    seen = set()
    with csv_path.open(newline="", encoding="utf-8") as handle:
        for r in csv.DictReader(handle):
            name, method = r["truth"], r["method"]
            n, jitter, seed = int(r["n"]), float(r["jitter"]), int(r["seed"] or 0)
            key = (name, method, n, jitter, seed)
            if key in seen:
                raise ValueError(f"duplicate trial: {key}")
            seen.add(key)
            x = knots(n, jitter, seed)
            f = TRUTHS[name]
            p = fits(x, f(x))[method]
            breaks = list(x[1:-1])
            if name == "plateau":
                breaks.extend((.32, .57))
            def squared_error(t):
                return (float(p(t)) - float(f(t))) ** 2
            area, _ = quad(squared_error, 0., 1., points=sorted(set(breaks)),
                           epsabs=5e-23, epsrel=5e-13, limit=150)
            independent = math.sqrt(area)
            original = float(r["rms"])
            audited.append({"truth": name, "method": method, "n": n, "jitter": jitter,
                            "seed": r["seed"], "registered_rms": original,
                            "adaptive_rms": independent, "abs_delta": abs(original-independent)})
    expected = {(f, m, n, j, s) for f in TRUTHS for m in ("linear", "pchip", "natural")
                for n in KNOT_COUNTS for j in JITTERS for s in (SEEDS if j else (0,))}
    if seen != expected:
        raise ValueError("CSV keys differ from the registered design")
    return audited


def endpoint_challenge():
    cases, cells = [], []
    for exponent in (2, 4):
        def truth(t):
            return np.power(t, exponent)
        for n in KNOT_COUNTS:
            for j in JITTERS[1:]:
                ratios = []
                for seed in SEEDS:
                    x = knots(n, j, seed)
                    curves = fits(x, truth(x))
                    a, b = (rms(curves[m], truth, x) for m in ("natural", "pchip"))
                    cases.append({"power": exponent, "n": n, "jitter": j, "seed": seed,
                                  "natural_rms": a, "pchip_rms": b, "ratio": a/b})
                    ratios.append(a/b)
                cells.append({"power": exponent, "n": n, "jitter": j, "pairs": len(ratios),
                              "natural_lower": sum(r < 1 for r in ratios),
                              "median_paired_ratio": median(ratios)})
    return cases, cells


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--registered", type=Path, default=Path("evidence/registered/trials.csv"))
    p.add_argument("--out", type=Path, default=Path("audit-results"))
    args = p.parse_args()
    audited = quadrature_audit(args.registered)
    cases, cells = endpoint_challenge()
    worst = max(audited, key=lambda r: r["abs_delta"])
    summary = {"adaptive_audit_rows": len(audited), "largest_abs_rms_disagreement": worst,
               "posthoc_paired_cases": len(cases), "posthoc_cells": cells}
    args.out.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.out) as temp:
        stage = Path(temp)
        write_csv(stage / "quadrature.csv", audited)
        write_csv(stage / "powers.csv", cases)
        (stage / "summary.json").write_text(json.dumps(summary, indent=2)+"\n")
        for output in stage.iterdir():
            output.replace(args.out / output.name)
    print(f'{len(audited)} RMS checks; largest absolute difference {worst["abs_delta"]:.6g}')
    print(f'{len(cases)} held-out pairs across {len(cells)} cells → {args.out}')


if __name__ == "__main__":
    main()
