"""Measure spatial frequency error. Use --help and the two subcommand help pages."""
import argparse
from contextlib import contextmanager
import csv
import json
import math
from pathlib import Path
import shutil

import numpy as np
from string_modes import assemble, make_mesh, solve, validate_nodes


@contextmanager
def fresh_directory(path):
    path.mkdir(parents=True, exist_ok=False)
    try:
        yield path
    except BaseException:
        shutil.rmtree(path)
        raise


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def measure(nodes, speed, weights, modes, epsilon):
    n = len(nodes) - 1
    if any(m < 1 or m >= n for m in modes):
        raise ValueError(f"mode must be in [1, {n - 1}]")
    K, M, D = assemble(nodes)
    rows = []
    for weight in weights:
        spec = solve(nodes, speed, weight, (K, M, D))
        for m in modes:
            i = m - 1
            rows.append(dict(elements=n, epsilon=epsilon, weight=weight, mode=m,
                             elements_per_wavelength_mean=2*n/m, exact_Hz=spec.exact[i],
                             fem_Hz=spec.fe[i], signed_relative_error=spec.error[i],
                             scaled_residual=spec.residual[i]))
    return rows, (K, M, D)


def series(argument, cast):
    values = [cast(token.strip()) for token in argument.split(",")]
    if len(values) != len(set(values)):
        raise ValueError("list entries must be distinct")
    return values


def spectrum(args):
    if args.nodes:
        if args.elements is not None or args.length is not None or args.epsilon != 0:
            raise ValueError("--nodes defines its own geometry; omit mesh generation options")
        nodes = validate_nodes(json.loads(args.nodes.read_text()))
        epsilon = ""
    else:
        nodes = make_mesh(32 if args.elements is None else args.elements,
                          1. if args.length is None else args.length, args.epsilon)
        epsilon = args.epsilon
    modes = range(1, len(nodes)-1) if args.modes == "all" else series(args.modes, int)
    rows, (K, M, D) = measure(nodes, args.speed, series(args.weights, float), modes, epsilon)
    with fresh_directory(args.out) as path:
        write_csv(path / "spectrum.csv", rows)
        (path / "nodes.json").write_text(json.dumps(nodes.tolist()) + "\n")
        # K_unit is geometric stiffness; multiply by c² to form the physical pencil.
        np.savez_compressed(path / "matrices.npz", K_unit=K, M_consistent=M, D_lumped=D,
                            speed_m_s=args.speed)
    print(f"{len(rows)} measurements written to {args.out}/spectrum.csv")
    print("weight   mode   exact/Hz        FEM/Hz        signed error")
    for row in rows[:12]:
        print("{weight:6.3f} {mode:6d} {exact_Hz:12.6g} {fem_Hz:13.7g} {signed_relative_error:+14.5%}".format(**row))


def study(out):
    rows = []
    orders = []
    for epsilon in (0., .25, .5):
        previous = {}
        for n in (12, 24, 48, 96):
            part, _ = measure(make_mesh(n, 1., epsilon), 100., (0., .5, 1.), range(1, n), epsilon)
            rows.extend(part)
            for row in part:
                if row["mode"] != 2:
                    continue
                weight = row["weight"]
                current = abs(row["signed_relative_error"])
                # Conservative warning for the target fixed mode on these meshes.
                floor = 64 * np.finfo(float).eps * (n / 2)**2 / (1 - abs(epsilon))
                if weight in previous:
                    old, old_floor = previous[weight]
                    p = math.log2(old / current) if old > old_floor and current > floor else ""
                    orders.append(dict(epsilon=epsilon, weight=weight, mode=2, coarse_n=n//2,
                                       fine_n=n, coarse_error_abs=old, fine_error_abs=current,
                                       observed_order=p, heuristic_roundoff_floor=floor))
                previous[weight] = current, floor
    with fresh_directory(out) as path:
        write_csv(path / "measurements.csv", rows)
        write_csv(path / "orders.csv", orders)
        figure(rows, path / "dispersion.png")
    print(f"{len(rows)} modal measurements, {len(orders)} order estimates and dispersion.png in {out}")


def figure(rows, path):
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    fig = Figure(figsize=(11.8, 4.2), layout="constrained")
    FigureCanvasAgg(fig)
    left, right = fig.subplots(1, 2)
    palette = ("#096a72", "#b24228", "#494981")
    for weight, color in zip((0., .5, 1.), palette):
        part = [r for r in rows if r["mode"] == 2 and r["epsilon"] == 0 and r["weight"] == weight]
        left.loglog([r["elements"] for r in part], [100*abs(r["signed_relative_error"]) for r in part],
                    color=color, marker={0.: "o", .5: "s", 1.: "x"}[weight],
                    markersize=8 if weight == 0 else 5, markerfacecolor="none", label=f"a = {weight:g}")
    left.set(xticks=[12,24,48,96], xticklabels=["12","24","48","96"], xlabel="Number of elements N",
             ylabel="Absolute frequency error (%)", title="Fixed mode 2  |  uniform mesh")
    left.minorticks_off()
    for epsilon, color in zip((0., .25, .5), palette):
        part = [r for r in rows if r["elements"] == 96 and r["weight"] == .5 and r["epsilon"] == epsilon]
        right.plot([r["mode"]/96 for r in part], [100*r["signed_relative_error"] for r in part],
                   color=color, label=f"ε = {epsilon:g}")
    right.axhline(0, color="#859191", lw=.75)
    right.set(xlabel="Mode fraction m/N", ylabel="Signed frequency error (%)",
              title="Full spectrum  |  half blend, N = 96")
    for ax in (left, right):
        ax.grid(alpha=.2)
        ax.legend(frameon=False)
        ax.spines[["right","top"]].set_visible(False)
    fig.savefig(path, dpi=150, metadata={"Software":"String Dispersion Lab"})


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True)
    s = sub.add_parser("spectrum", help="solve a string and export frequencies, nodes and matrices")
    s.add_argument("--elements", type=int, help="2..512, default 32")
    s.add_argument("--length", type=float, help="metres, default 1")
    s.add_argument("--speed", type=float, default=100., help="metres per second (default 100)")
    s.add_argument("--epsilon", type=float, default=0., help="successive spans h(1+ε), h(1−ε)")
    s.add_argument("--nodes", type=Path, help="JSON array of node positions, in metres, starting at 0")
    s.add_argument("--weights", default="0,.5,1", help="comma-separated consistent mass fractions")
    s.add_argument("--modes", default="all", help="all or comma-separated one-based mode numbers")
    s.add_argument("--out", type=Path, required=True, help="a new output directory")
    s.set_defaults(handler=spectrum)
    e = sub.add_parser("study", help="reproduce the preset convergence and full-spectrum experiment")
    e.add_argument("--out", type=Path, required=True, help="a new output directory")
    e.set_defaults(handler=lambda args: study(args.out))
    args = p.parse_args()
    try:
        args.handler(args)
    except (ValueError, TypeError, OSError, FloatingPointError, ArithmeticError, np.linalg.LinAlgError) as exc:
        p.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    main()
