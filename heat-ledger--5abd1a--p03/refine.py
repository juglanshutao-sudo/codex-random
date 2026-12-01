"""Exploratory grid refinement and sensitivity to initial short-wave amplitude."""
import argparse
import math
from pathlib import Path
from experiment import metrics, save


def convergence():
    for method in ("FE", "BE"):
        for r in (1/6, 1/4, 1/2):
            previous = None
            for n in (16, 32, 64, 128, 256):
                steps = round(n*n/(64*r))
                row = metrics(method, n, steps, [(3, 1)])
                error = row["pde_error"]
                order = "" if previous is None else math.log2(previous / error)
                yield dict(mode=3, observed_order=order, **row)
                previous = error


def perturbation():
    n = 32
    for exponent in (None, -12, -10, -8, -6, -4, -2):
        eps = 0 if exponent is None else 10.0**exponent
        for method, steps in (("FE", 17), ("BE", 8)):
            yield dict(short_amplitude=eps, **metrics(method, n, steps, [(1, 1), (3, .25), (n-1, eps)]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("data"))
    target = parser.parse_args().out
    target.mkdir(parents=True, exist_ok=True)
    grid = list(convergence())
    perturb = list(perturbation())
    save(target/"refinement.csv", grid)
    save(target/"perturbation.csv", perturb)
    for row in grid:
        if row["cells"] == 256:
            print(f'{row["method"]} r={row["r"]:.6g} terminal order={row["observed_order"]:.6g}')
    for fe, be in zip(perturb[::2], perturb[1::2]):
        print(f'amplitude={fe["short_amplitude"]:.1g} FE={fe["pde_error"]:.6g} BE={be["pde_error"]:.6g}')


if __name__ == "__main__":
    main()
