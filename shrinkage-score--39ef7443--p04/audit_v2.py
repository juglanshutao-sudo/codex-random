"""Reproduce the fine-grid check, Gaussian spherical counterexample and t6 cases."""
import argparse
from pathlib import Path

from study import BASE, META, grid, write_rows
from shrinkage import GRID, data_seed, draw, fit_sample, population, risk
import numpy as np


def curves(law, spectrum, p, n, rep, base, grid):
    cov = population(p, spectrum)
    x = draw(data_seed(base, law, spectrum, p, n, rep), n, np.linalg.cholesky(cov), law)
    sample = fit_sample(x)
    f, s = risk(sample, grid, cov)
    i, j = np.argmin(f), np.argmin(s)
    return (grid[i], grid[j], sample.eig.mean(), s[i] - s[j],
            sample.eig.min(), sample.eig.max())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    out = parser.parse_args().out
    out.mkdir(parents=True, exist_ok=True)
    header = ["law","spectrum","p","n","seed","rep","fro_alpha","score_alpha","sample_scale",
              "score_cost","min_eigenvalue","max_eigenvalue"]
    rows = []
    for rep in range(1000):
        args = ("gaussian", "sphere", 2, 4)
        rows.append([*args, 91723, rep, *curves(*args, rep, 91723, GRID)])
    write_rows(out/"gaussian_sphere.csv", header, rows)

    rows = []
    for law, spectrum, p, n, _ in grid("full"):
        if law != "t6" or spectrum != "sphere":
            continue
        for rep in range(100):
            result = curves(law, spectrum, p, n, rep, BASE, GRID)
            if result[0] != result[1]:
                rows.append([law,spectrum,p,n,BASE,rep,*result])
    write_rows(out/"t6_sphere_exceptions.csv", header, rows)

    fine = np.linspace(0,1,1001)
    args = ("gaussian","spike",16,21)
    rows = [[*args,BASE,rep,*curves(*args,rep,BASE,fine)] for rep in range(100)]
    write_rows(out/"fine_grid.csv", header, rows)


if __name__ == "__main__":
    main()
