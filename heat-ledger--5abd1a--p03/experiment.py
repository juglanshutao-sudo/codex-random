"""Run all preregistered cases from PROTOCOL.md and produce machine-readable results."""
import argparse
import csv
from pathlib import Path
from heat import difference, factor, measure, norm, simulate

T = 1/64
GRIDS = (32, 64, 128)
RATIOS = (1/8, 1/6, 1/4, 1/2, 1, 2)
METHODS = ("FE", "BE")


def metrics(method, n, steps, modes):
    r = T*n*n/steps
    initial, y, pde, sem = simulate(method, n, steps, T, modes)
    scale = norm(initial)
    return dict(method=method, cells=n, steps=steps, time=T, r=r,
                kernel_sweeps=steps if method == "FE" else 1+2*steps,
                rho=max(abs(factor(method, n, r, k)) for k in (1, n-1)),
                pde_error=difference(y, pde)/scale,
                time_error=difference(y, sem)/scale,
                space_error=difference(sem, pde)/scale)


def sweep():
    for n in GRIDS:
        for r in RATIOS:
            steps = round(T*n*n/r)
            for k in (1, 3, n-1):
                for method in METHODS:
                    yield dict(mode=k, gain_observed=measure(method, n, r, k),
                               gain_theory=factor(method, n, r, k),
                               **metrics(method, n, steps, [(k, 1.0)]))


def budgets():
    for n in GRIDS:
        q = n*n//64
        for name, m in (("fine", 2*q), ("coarse", q//2)):
            for method in METHODS:
                steps = 2*m+1 if method == "FE" else m
                yield dict(budget=name, **metrics(method, n, steps, [(1, 1), (3, .25), (n-1, .01)]))


def save(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def evaluate(rows, pairs):
    high = [x for x in rows if x["mode"] == x["cells"]-1 and x["r"] in (.5, 1, 2)]
    def stable_as_predicted(x):
        g = x["gain_observed"]
        if x["method"] == "BE":
            return 0 < g < 1
        return abs(g) <= 1 if x["r"] == .5 else abs(g) > 1
    checks = [stable_as_predicted(x) and abs(x["gain_theory"]-x["gain_observed"]) <= 1e-11 for x in high]
    print(f"H1 {sum(checks)}/{len(checks)} highest-mode cases")
    winners = []
    for fe, be in zip(pairs[::2], pairs[1::2]):
        assert fe["kernel_sweeps"] == be["kernel_sweeps"]
        fe_wins = fe["pde_error"] < be["pde_error"]
        winners.append(fe_wins if fe["budget"] == "fine" else be["pde_error"] < fe["pde_error"])
        print(f'{fe["budget"]:6} N={fe["cells"]:3} sweeps={fe["kernel_sweeps"]:4} errors FE={fe["pde_error"]:.6g} BE={be["pde_error"]:.6g}')
    print(f"H2 {sum(winners)}/{len(winners)} budget comparisons")
    a, b = [x for x in rows if x["cells"] == 64 and x["mode"] == 3 and x["method"] == "BE" and x["r"] in (.5, 2)]
    ratio = b["pde_error"]/a["pde_error"]
    h3 = a["rho"] <= 1 and b["rho"] <= 1 and ratio >= 2
    print(f'H3 {h3} error ratio={ratio:.6g} rho=({a["rho"]:.6g},{b["rho"]:.6g})')
    print(f'{len(rows)} sweep rows, {len(pairs)} budget rows; max one-step gain discrepancy {max(abs(x["gain_observed"]-x["gain_theory"]) for x in rows):.3g}')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("data"))
    out = parser.parse_args().out
    out.mkdir(parents=True, exist_ok=True)
    rows, pairs = list(sweep()), list(budgets())
    save(out/"sweep.csv", rows)
    save(out/"budget.csv", pairs)
    evaluate(rows, pairs)
