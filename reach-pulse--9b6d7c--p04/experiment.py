"""Recreate reference tables for the prescribed experiments in a fresh directory."""
import argparse
from fractions import Fraction
from pathlib import Path

from pulse import write_csv
from routing import Reach, route, row_dicts
from v0 import solve


def triangle(dt):
    """Fixed physical hydrograph, 8 h rise and 16 h recession."""
    end = int(24 / dt)
    return [max(0., min(5 * n * dt, 2.5 * (24 - n * dt))) for n in range(end + 1)]


def sign_sweep():
    # Exact fractions at both boundaries and at representative interior/exterior points.
    rows = []
    for j in range(11):
        x = Fraction(j, 20)
        dts = set(Fraction(n, 20) for n in range(1, 61))
        dts.update(d for d in (2*x, 2*(1-x)) if d > 0)
        for dt in sorted(dts):
            inlet = out = Fraction(0)
            impulse = []
            for current in [1, 0, 0]:
                out = solve(inlet, current, out, dt, Fraction(1), x)
                impulse.append(out)
                inlet = current
            first = next((i for i, value in enumerate(impulse, 1) if value < 0), None)
            observed = first is None
            predicted = 2 * x <= dt <= 2 * (1-x)
            if observed != predicted:
                raise ValueError(f"符号判据不匹配 x={x}, dt/K={dt}")
            rows.append(dict(x=x, dt_over_k=dt, h0=impulse[0], h1=impulse[1],
                             h2=impulse[2], first_negative_step=first,
                             inside_closed_band=predicted))
    return rows


def run(directory):
    directory.mkdir(parents=True, exist_ok=True)
    all_rows, metrics = [], []
    for shape, dts in [("pulse", [1., 2., 4., 6., 8.]),
                       ("triangle", [.5, 1., 2., 4., 8.])]:
        for dt in dts:
            flow = [0., 1., 0.] if shape == "pulse" else triangle(dt)
            rows, summary = route(Reach(4., .25, dt), flow)
            all_rows.extend(dict(event=shape, dt_h=dt, **r) for r in row_dicts(rows))
            metrics.append(dict(event=shape, **summary))
    write_csv(directory / "samples.csv", all_rows)
    write_csv(directory / "events.csv", metrics)
    write_csv(directory / "sign_sweep.csv", sign_sweep())
    return all_rows, metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="重建 10 场演算与有理数脉冲扫描")
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    rows, metrics = run(args.directory)
    print(f"{len(metrics)} events, {len(rows)} time samples, 660 exact sign tests.")
