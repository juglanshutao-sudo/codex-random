"""Window counts in a unit square, with independent replication at the map level."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np
from scipy.stats import t

MODELS = ("uniform", "jitter")
BOUNDARIES = ("torus", "clipped")


def read_points(path):
    with Path(path).open(newline="", encoding="utf-8-sig") as stream:
        rows = csv.DictReader(stream)
        if not rows.fieldnames or not {"x", "y"}.issubset(rows.fieldnames):
            raise ValueError("point CSV needs x,y columns")
        points = np.array([(float(row["x"]), float(row["y"])) for row in rows])
    if not len(points) or not np.all(np.isfinite(points) & (points >= 0) & (points < 1)):
        raise ValueError("points must lie in [0,1)² and the CSV must be non-empty")
    return points


def check_radii(values):
    radii = np.unique(np.asarray(values, dtype=float))
    if not len(radii) or not np.all(np.isfinite(radii) & (radii > 0) & (radii <= 0.5)):
        raise ValueError("radii require 0 < r <= 1/2")
    return radii


def draw_maps(m, jitter, seed, group):
    generators = [np.random.default_rng([seed, m, group, stream]) for stream in range(3)]
    cells = np.indices((m, m)).reshape(2, -1).T
    perturbed = (cells + 0.5 + jitter * (generators[1].random(cells.shape) - 0.5)) / m
    return (generators[0].random(cells.shape),
            (perturbed + generators[1].random(2)) % 1), generators[2]


def count_windows(points, centers, radii, periodic):
    counts = np.empty((len(centers), len(radii)), dtype=np.int32)
    for start in range(0, len(centers), 64):
        current = centers[start:start+64]
        dx = np.abs(current[:, None, 0] - points[:, 0])
        dy = np.abs(current[:, None, 1] - points[:, 1])
        if periodic:
            dx = np.minimum(dx, 1 - dx)
            dy = np.minimum(dy, 1 - dy)
        squared = dx * dx + dy * dy
        for index, radius in enumerate(radii):
            counts[start:start+len(current), index] = np.count_nonzero(squared <= radius**2, axis=1)
    return counts


def save_rows(path, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def evaluate_maps(args, m, radii):
    shape = (args.maps, 2, 2, 2, args.windows, len(radii))
    raw = np.empty(shape, dtype=np.uint16 if m*m <= 65535 else np.uint32)
    for group in range(args.maps):
        maps, rng = draw_maps(m, args.jitter, args.seed, group)
        centers = rng.random((2*args.windows, 2))
        for model, points in enumerate(maps):
            for boundary in range(2):
                values = count_windows(points, centers, radii, periodic=boundary == 0)
                raw[group, model, boundary] = values.reshape(2, args.windows, -1)
    np.savez_compressed(args.out / f"counts_m{m}.npz", counts=raw, radii=radii)
    return raw


def summarize(raw, m, radii, family_size):
    # Map, model, boundary, batch, center, radius. Each batch estimates
    # conditional variance using independent centers on that fixed point set.
    batches = raw.var(axis=4, ddof=1)
    per_map = batches.mean(axis=3)
    means = raw.mean(axis=(3, 4))
    sample_count = len(raw)
    detail, summary, comparisons = [], [], []
    for i, radius in enumerate(radii):
        p = math.pi * radius**2
        mu = m*m*p
        theory = mu*(1-p)
        for model, model_name in enumerate(MODELS):
            for boundary, boundary_name in enumerate(BOUNDARIES):
                names = dict(m=m, radius=radius, scale=radius*m, model=model_name, boundary=boundary_name)
                batch = batches[:, model, boundary, :, i]
                values = per_map[:, model, boundary, i]
                map_means = means[:, model, boundary, i]
                for g in range(sample_count):
                    detail.append(dict(**names, group=g, mean=map_means[g],
                                       var_first=batch[g, 0], var_second=batch[g, 1], variance=values[g]))
                spread = np.std(values, ddof=1)
                mc = np.sqrt(np.mean((batch[:, 0] - batch[:, 1])**2)/4)
                mean_ok = abs(map_means.mean()-mu) <= 4.5 * map_means.std(ddof=1)/math.sqrt(sample_count) + 1e-10
                variance_ok = abs(values.mean()-theory) <= 4.5 * spread/math.sqrt(sample_count) + 1e-10
                summary.append(dict(**names, count_mean=map_means.mean(), variance=values.mean(),
                                    raw_map_sd=spread, window_mc_se=mc,
                                    corrected_map_sd=math.sqrt(max(0.0, spread**2 - mc**2)),
                                    model_mean_se=spread/math.sqrt(sample_count),
                                    Np=mu, fixed_N=theory,
                                    mean_check=("pass" if mean_ok else "alert") if boundary == 0 else "",
                                    variance_check=("pass" if variance_ok else "alert")
                                    if (boundary, model) == (0, 0) else ""))
        uniform, jitter = per_map[:, 0, 0, i], per_map[:, 1, 0, i]
        delta = jitter - uniform
        band = 2 <= m*radius <= m/4
        upper = (delta.mean() + t.ppf(1-.05/family_size, sample_count-1)
                 * delta.std(ddof=1)/math.sqrt(sample_count)) if band else None
        comparisons.append(dict(m=m, radius=radius, scale=radius*m, ratio=jitter.mean()/uniform.mean()
                                if uniform.mean() else "", paired_diff=delta.mean(),
                                paired_sd=delta.std(ddof=1), band=int(band), upper_joint=upper,
                                supported=int(upper < 0) if band else ""))
    return detail, summary, comparisons


def render(rows, sizes, target):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(2, len(sizes), squeeze=False, figsize=(3.85*len(sizes), 6.4))
    colors = {"uniform":"#26619d", "jitter":"#bd581a"}
    for column, m in enumerate(sizes):
        section = [row for row in rows if row["m"] == m]
        for model in MODELS:
            for boundary in BOUNDARIES:
                local = [s for s in section if s["model"] == model and s["boundary"] == boundary]
                x = [s["scale"] for s in local]
                if boundary == "torus":
                    axes[0, column].plot(x, [s["variance"] for s in local], "o-", lw=1.6,
                                         ms=3, c=colors[model], label=model)
                axes[1, column].plot(x, [s["count_mean"]/s["Np"] for s in local],
                                     "-" if boundary == "torus" else "--",
                                     c=colors[model], label=f"{model}, {boundary}")
        source = [s for s in section if s["model"] == "uniform" and s["boundary"] == "torus"]
        for key, label, linestyle in [("fixed_N","Binomial","--"), ("Np","Poisson",":")]:
            axes[0, column].plot(x, [s[key] for s in source], linestyle, c="#333333", label=label)
        for ax in axes[:, column]:
            ax.set_xscale("log")
            ax.grid(alpha=.18)
        axes[0, column].set_yscale("log")
        axes[0, column].set_title(f"{m} × {m} points")
        axes[1, column].set_xlabel("Window radius / cell width")
        low, high = axes[1, column].get_ylim()
        axes[1, column].set_ylim(min(.50, low), max(1.07, high))
    axes[0, 0].set_ylabel("Window-count variance")
    axes[1, 0].set_ylabel("Mean count / nominal mean")
    axes[0, 0].legend(fontsize=8)
    axes[1, 0].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(target, dpi=160)
    plt.close(fig)


def scan(args):
    if args.maps < 2 or args.windows < 2 or args.seed < 0 or min(args.sizes) < 2:
        raise ValueError("maps, windows and grid size must be >= 2, seed >= 0")
    if not 0 <= args.jitter <= 1:
        raise ValueError("jitter must lie in [0,1]")
    sizes = sorted(set(args.sizes))
    radii_by_size = {m: check_radii([s/m for s in args.scales] + args.fractions) for m in sizes}
    family = sum(np.count_nonzero((rr*m >= 2) & (rr*m <= m/4)) for m, rr in radii_by_size.items())
    args.out.mkdir(parents=True, exist_ok=True)
    parameters = dict(vars(args), out=str(args.out), array_axes=["group", "model", "boundary", "batch", "center", "radius"],
                      model_order=MODELS, boundary_order=BOUNDARIES)
    (args.out / "run.json").write_text(json.dumps(parameters, indent=2) + "\n")
    rows, summaries, comparisons = [], [], []
    for m, radii in radii_by_size.items():
        raw = evaluate_maps(args, m, radii)
        detail, summary, comparison = summarize(raw, m, radii, family)
        rows.extend(detail)
        summaries.extend(summary)
        comparisons.extend(comparison)
        print(f"m={m}, groups={len(raw)}, N={m*m}, radius levels={len(radii)}")
    save_rows(args.out / "maps.csv", rows)
    save_rows(args.out / "summary.csv", summaries)
    save_rows(args.out / "comparisons.csv", comparisons)
    render(summaries, sizes, args.out / "curves.png")
    alarms = sum(row[key] == "alert" for row in summaries for key in ("mean_check", "variance_check"))
    supported = sum(row["supported"] == 1 for row in comparisons)
    print(f"diagnostic alerts={alarms}, adjusted upper bounds below zero={supported}/{family}")


def inspect_points(args):
    if args.windows < 2 or args.seed < 0:
        raise ValueError("windows must be >= 2 and seed >= 0")
    points = read_points(args.points)
    radii = check_radii(args.radii)
    centers = np.random.default_rng(args.seed).random((args.windows, 2))
    raw = count_windows(points, centers, radii, args.boundary == "torus")
    print("radius,mean,sample_variance,exact_torus_variance")
    for radius, column in zip(radii, raw.T):
        reference = ""
        if args.boundary == "torus" and len(points) <= 300:
            from disk_overlap import torus_disk_variance
            reference = f"{torus_disk_variance(points, radius):.9f}"
        print(f"{float(radius)!r},{column.mean():.9f},{column.var(ddof=1):.9f},{reference}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("scan", help="replicate equal-density map ensembles")
    run.add_argument("--sizes", type=int, nargs="+", default=[12,24,48])
    run.add_argument("--scales", type=float, nargs="*", default=[.15,.5,1,2])
    run.add_argument("--fractions", type=float, nargs="*", default=[.125,.25,.45,.5])
    run.add_argument("--jitter", type=float, default=1)
    run.add_argument("--maps", type=int, default=32)
    run.add_argument("--windows", type=int, default=512)
    run.add_argument("--seed", type=int, default=41769)
    run.add_argument("--out", type=Path, required=True)
    inspect = commands.add_parser("inspect", help="scan a supplied point map in [0,1)²")
    inspect.add_argument("points", type=Path)
    inspect.add_argument("--radii", type=float, nargs="+", required=True)
    inspect.add_argument("--boundary", choices=BOUNDARIES, default="torus")
    inspect.add_argument("--windows", type=int, default=4096)
    inspect.add_argument("--seed", type=int, default=41769)
    args = parser.parse_args()
    try:
        (scan if args.command == "scan" else inspect_points)(args)
    except (ValueError, OSError, TypeError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
