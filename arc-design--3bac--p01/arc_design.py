"""Arc Design • equal-budget acquisition experiments on partial circles."""
import argparse
import csv
from dataclasses import asdict, dataclass
import hashlib
import io
import json
import math
import os
from pathlib import Path
import platform
import tempfile

import numpy as np
import scipy
from scipy.optimize import least_squares

PLANS = ("uniform", "three")
SCENARIOS = ("ideal", "site", "placement")
CENTER = np.array([3., -2.])
RADIUS = 10.
MID_ANGLE = .7
CAP = .25
MARGIN = .85


def allocation(plan, count):
    """Integer IDs on a common grid, ordered by nominal position."""
    if count < 4 or count % 4:
        raise ValueError("touch count must be a positive multiple of four")
    if plan == "uniform":
        return np.arange(0, 2*count-1, 2)
    if plan == "three":
        return np.repeat([0, count-1, 2*count-2], [count//4, count//2, count//4])
    raise ValueError("unknown plan")


def stream(seed, aperture, trial, purpose):
    key = f"AD-1/{seed}/{float(aperture).hex()}/{trial}/{purpose}".encode()
    return np.random.Generator(np.random.PCG64(int.from_bytes(hashlib.sha256(key).digest(), "big")))


def acquire(plan, aperture, count, noise, scenario, seed, trial):
    sites = allocation(plan, count)
    if scenario not in SCENARIOS:
        raise ValueError("unknown scenario")
    half = math.radians(aperture) / 2
    nominal = (sites / (count-1) - 1) * half
    angle = nominal.copy()
    offsets = np.zeros(count)
    if scenario == "placement":
        jitter = stream(seed, aperture, trial, "placement").uniform(-.04*half, .04*half, 2*count-1)
        angle = np.clip(angle + jitter[sites], -half, half)
    if scenario == "site":
        offset_grid = stream(seed, aperture, trial, "site").normal(0, .005*RADIUS, 2*count-1)
        offsets = offset_grid[sites]
    normals = np.column_stack((np.cos(angle+MID_ANGLE), np.sin(angle+MID_ANGLE)))
    touch = stream(seed, aperture, trial, "touch").normal(0, RADIUS*noise, (count, 2))
    points = CENTER + normals * (RADIUS+offsets[:, None]) + touch
    return sites, np.rad2deg(nominal), np.rad2deg(angle), offsets, points


@dataclass
class Fit:
    status: str
    x: float | None = None
    y: float | None = None
    radius: float | None = None
    rms: float | None = None
    evaluations: int = 0


def radial_residual(center, points):
    long_radius = np.hypot(*center)
    d = np.hypot(*(points - center).T)
    if long_radius <= 1:
        return d - d.mean()
    # Cancel the common |center| term algebraically before subtracting the mean.
    offsets = (np.sum(points*points, axis=1) - 2 * (points @ center)) / (d + long_radius)
    return offsets-offsets.mean()


def radial_jacobian(center, points):
    delta = center - points
    d = np.hypot(*delta.T)
    directions = np.divide(delta, d[:, None], out=np.zeros_like(delta), where=d[:, None] > 0)
    return directions - directions.mean(axis=0)


def fit_circle(points):
    """One local geometric estimator; only the XY observations are visible."""
    p = np.asarray(points, dtype=float)
    if p.ndim != 2 or p.shape[1] != 2 or len(p) < 3 or not np.isfinite(p).all():
        raise ValueError("expected at least three finite x,y coordinates")
    origin = p.mean(axis=0)
    q = p-origin
    scale = np.hypot(*q.T).max()
    if scale == 0:
        return Fit("rank_deficient")
    q /= scale
    if np.linalg.matrix_rank(q) < 2:
        return Fit("rank_deficient")
    z = np.sum(q*q, axis=1)
    start = np.linalg.lstsq(2*q, z-z.mean(), rcond=None)[0]
    result = least_squares(radial_residual, start, jac=radial_jacobian, args=(q,),
                           max_nfev=200, ftol=1e-12, xtol=1e-12, gtol=1e-12)
    if not result.success:
        return Fit("nonconverged", evaluations=result.nfev)
    center = origin + scale * result.x
    radius = scale*np.hypot(*(q-result.x).T).mean()
    rms = scale*np.sqrt(np.mean(result.fun**2))
    if not np.isfinite([*center, radius, rms]).all() or radius <= 0:
        return Fit("invalid_result", evaluations=result.nfev)
    return Fit("ok", *map(float, center), float(radius), float(rms), result.nfev)


def score(fit):
    error = None if fit.status != "ok" else fit.radius / RADIUS - 1
    return error, CAP if error is None else min(abs(error), CAP)


def trial_row(aperture, count, noise, scenario, seed, trial):
    row = dict(seed=seed, aperture=aperture, touches=count, noise=noise, scenario=scenario,
               trial=trial)
    for plan in PLANS:
        points = acquire(plan, aperture, count, noise, scenario, seed, trial)[-1]
        fingerprint = hashlib.sha256(np.ascontiguousarray(points, dtype="<f8").tobytes()).hexdigest()
        fit = fit_circle(points)
        error, loss = score(fit)
        fields = {**asdict(fit), "relative_error": error, "loss": loss, "points_sha256": fingerprint}
        row.update({f"{plan}_{key}": value for key, value in fields.items()})
    return row


def summarize(rows):
    first = rows[0]
    aperture, scenario = first["aperture"], first["scenario"]
    summary = {key: first[key] for key in ("seed","aperture","touches","noise","scenario")}
    summary["pairs"] = len(rows)
    losses = {}
    for plan in PLANS:
        errors = np.array([r[f"{plan}_relative_error"] for r in rows if r[f"{plan}_status"] == "ok"])
        losses[plan] = np.array([r[f"{plan}_loss"] for r in rows])
        summary.update({
            f"{plan}_loss": float(losses[plan].mean()),
            f"{plan}_failed": len(rows)-len(errors),
            f"{plan}_large": int(np.sum(np.abs(errors) >= CAP)),
            f"{plan}_median_error": float(np.median(errors)) if errors.size else None,
            f"{plan}_p90_abs": float(np.quantile(np.abs(errors), .90)) if errors.size else None,
        })
    contrast = losses["three"] - MARGIN*losses["uniform"]
    rng = stream(first["seed"], aperture, 0, "bootstrap-"+scenario)
    # Bounded memory when running larger studies.
    draws = [contrast[rng.integers(len(rows), size=(1, len(rows)))].mean() for _ in range(5000)]
    low, high = np.quantile(draws, [.025,.975])
    summary.update(mean_contrast=float(contrast.mean()), ci_low=float(low), ci_high=float(high))
    summary["loss_ratio"] = (summary["three_loss"]/summary["uniform_loss"]
                             if summary["uniform_loss"] > 0 else None)
    registered = (first["seed"] == 271828 and aperture == 60 and first["touches"] == 32
                  and first["noise"] == .005 and scenario == "ideal" and len(rows) == 512)
    summary["ad1"] = ("supported" if high < 0 else "contradicted" if low > 0 else "insufficient"
                      ) if registered else "descriptive"
    return summary


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False)+"\n", encoding="utf-8")


def sweep(args):
    target = args.out
    if target.exists():
        raise ValueError(f"output path already exists: {target}")
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as parent:
        staging = Path(parent)/"results"
        staging.mkdir()
        summaries = []
        with (staging/"pairs.csv").open("w", newline="", encoding="utf-8") as f:
            writer = None
            for aperture in args.spans:
                for scenario in args.scenarios:
                    rows = [trial_row(aperture, args.touches, args.noise, scenario, args.seed, i)
                            for i in range(args.trials)]
                    if writer is None:
                        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
                        writer.writeheader()
                    writer.writerows(rows)
                    summaries.append(summarize(rows))
        write_csv(staging/"summary.csv", summaries)
        write_json(staging/"manifest.json", dict(protocol="AD-1", python=platform.python_version(),
                   numpy=np.__version__, scipy=scipy.__version__, seed=args.seed, spans=args.spans,
                   scenarios=args.scenarios, trials_per_cell=args.trials, touches=args.touches,
                   noise_sd_over_radius=args.noise, radius=RADIUS, center=CENTER.tolist(),
                   protocol_sha256=hashlib.sha256(Path(__file__).with_name("PROTOCOL.md").read_bytes()).hexdigest()))
        os.rename(staging, target)
    print(f"{len(summaries)} cells, {len(summaries)*args.trials} pairs → {target}")


def sample(args):
    rows = []
    for plan in PLANS:
        sites, nominal, angle, offset, points = acquire(plan, args.span, args.touches, args.noise,
                                                       args.scenario, args.seed, args.trial)
        for i, xy in enumerate(points):
            rows.append(dict(plan=plan, touch=i, site=int(sites[i]), nominal_deg=nominal[i],
                             actual_deg=angle[i], site_offset=offset[i], x=xy[0], y=xy[1]))
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    print(buf.getvalue(), end="")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    run = sub.add_parser("sweep", help="simulate matched acquisitions and compute paired intervals")
    replay = sub.add_parser("sample", help="print all observed and nominal coordinates for one pair")
    for p in (run, replay):
        p.add_argument("--seed", type=int, default=271828)
        p.add_argument("--touches", type=int, default=32)
        p.add_argument("--noise", type=float, default=.005, help="per-coordinate SD / radius")
    run.add_argument("--out", type=Path, required=True, help="new output directory")
    run.add_argument("--spans", type=float, nargs="+", default=[30.,60.,120.])
    run.add_argument("--scenarios", choices=SCENARIOS, nargs="+", default=list(SCENARIOS))
    run.add_argument("--trials", type=int, default=512)
    replay.add_argument("--span", type=float, default=60.)
    replay.add_argument("--scenario", choices=SCENARIOS, default="ideal")
    replay.add_argument("--trial", type=int, default=0)
    args = parser.parse_args()
    spans = args.spans if args.action == "sweep" else [args.span]
    if any(not 0 < span < 360 for span in spans) or len(set(spans)) != len(spans):
        parser.error("distinct apertures must be between 0 and 360 degrees, exclusive")
    if not math.isfinite(args.noise) or args.noise < 0:
        parser.error("noise must be finite and nonnegative")
    if args.touches < 4 or args.touches % 4:
        parser.error("touches must be a positive multiple of four")
    try:
        if args.action == "sweep":
            if args.trials < 2 or len(set(args.scenarios)) != len(args.scenarios):
                parser.error("specify at least two trials and distinct scenarios")
            sweep(args)
        else:
            if args.trial < 0:
                parser.error("trial must be nonnegative")
            sample(args)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
