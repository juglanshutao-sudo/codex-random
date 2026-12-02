"""Post-review comparisons on shifted endpoints, coarse grids and multiple laps."""
import argparse
import json
from itertools import product
from pathlib import Path

import numpy as np

from transport import Case, exact
from wind import SHAPES, comparison, pair, profile, write_table


def linear_solutions(initial, courant, steps):
    """Power each Fourier mode by the symbol of the corresponding circulant matrix."""
    theta = 2 * np.pi * np.fft.fftfreq(len(initial))
    c = abs(courant)
    upwind = 1 - c + c * np.exp(-1j * np.sign(courant) * theta)
    lw = 1 - 1j * courant * np.sin(theta) + courant**2 * (np.cos(theta) - 1)
    coefficients = np.fft.fft(initial)
    return tuple(np.fft.ifft(coefficients * symbol**steps).real for symbol in (upwind, lw))


def conditions():
    for shape, n, speed, cap, time in product(SHAPES, (31, 63, 127),
                                              (-1.3, 1.3), (.7, 1.0), (.413, 2.413)):
        yield "odd_grid", Case(shape, n, cap, speed, .25, time)
    for shape in SHAPES:
        yield "review_example", Case(shape, 127, .7, -1, .25, .413)
        yield "huge_phase", Case(shape, 64, 1, 1, float(2**59), .375)
    yield "positive_error_tie", Case("sine", 4, .5, 1, 0, .125)
    for speed in (-1, 1):
        yield "zero_error_tie", Case("hat", 64, .5, speed, 0, 1/128)


def evaluate(label, case):
    curves, metrics = pair(case)
    initial = exact(case, 0)
    target = exact(case, case.time)
    count = metrics[0]["steps"]
    c = metrics[0]["actual_cfl"]
    baseline, lw = linear_solutions(initial, np.copysign(c, case.speed), count)
    excess = max(0.0, lw.max() - initial.max(), initial.min() - lw.min())
    row = dict(label=label, **comparison(case, metrics), steps=count, actual_cfl=c,
               spectral_upwind_linf=float(abs(baseline - curves["upwind"]).max()),
               lw_l1=float(abs(lw - target).mean()), lw_final_excess=float(excess),
               minmod_all_steps_excess=metrics[1]["bounds_excess"])
    samples = []
    if label == "review_example":
        samples = profile(case, curves)
        for i, cell in enumerate(samples):
            cell["lax_wendroff"] = lw[i]
    return row, samples


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    rows, samples = [], []
    for label, case in conditions():
        row, cells = evaluate(label, case)
        rows.append(row)
        samples.extend(cells)
    write_table(args.out / "stress_cases.csv", rows)
    write_table(args.out / "stress_profiles.csv", samples)
    off_grid = [r for r in rows if r["label"] == "odd_grid"]
    summary = dict(pairs=len(rows), odd_grid_pairs=len(off_grid),
                   max_spectral_upwind_linf=max(r["spectral_upwind_linf"] for r in rows),
                   max_minmod_all_steps_excess=max(r["minmod_all_steps_excess"] for r in rows))
    for shape in SHAPES:
        group = [r for r in off_grid if r["shape"] == shape]
        summary[shape] = dict(odd_grid_pairs=len(group),
                              wins=sum(r["win"] for r in group),
                              worst_ratio=max(r["ratio"] for r in group),
                              max_lw_final_excess=max(r["lw_final_excess"] for r in group))
    report = json.dumps(summary, indent=2, allow_nan=False)
    (args.out / "stress_summary.json").write_text(report + "\n", encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
