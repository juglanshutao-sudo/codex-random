"""Paired finite-window traffic experiment. Run --help for usage."""
import argparse
import csv
from fractions import Fraction
import gzip
import io
import json
from pathlib import Path
import tempfile

import numpy as np

from src.engine import Ring

HERE = Path(__file__).resolve().parent
FIELDS = "length cars requested_density model seed horizon window steps free_distance jam_distance free_flow jam_flow delta".split()


def validate(c):
    for field in ("lengths", "horizons", "primary_lengths"):
        items = c[field]
        if not items or sorted(set(items)) != items or not all(type(x) is int and 1 <= x <= 1000000 for x in items):
            raise ValueError(f"{field} must contain increasing positive integers up to one million")
    densities = [Fraction(x) for x in c["densities"]]
    if (not densities or len(set(densities)) != len(densities) or
            any(not 0 < d <= 1 for d in densities) or Fraction(c["primary_density"]) not in densities):
        raise ValueError("densities must be distinct in (0,1], including the primary")
    if any(not (1 <= (n*d).__floor__() <= n) for n in c["lengths"] for d in densities):
        raise ValueError("density too small for the chosen ring")
    if not set(c["primary_lengths"]) <= set(c["lengths"]):
        raise ValueError("primary_lengths must be among lengths")
    for field, low, high in (("tail",1,min(c["horizons"])), ("seeds",2,10000),
            ("seed_start",0,2**64-c["seeds"]), ("bootstrap_seed",0,2**64-1),
            ("bootstrap_draws",200,100000), ("vmax",0,254)):
        if type(c[field]) is not int or not low <= c[field] <= high:
            raise ValueError(f"{field} must be an integer in [{low}, {high}]")
    if not (0 <= c["moving_p"] <= 1 and 0 <= c["stopped_p"] <= 1 and c["threshold"] >= 0
            and np.isfinite(c["threshold"])):
        raise ValueError("invalid probabilities or threshold")
    return densities


def write_csv(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def sample(c, densities, folder, engine):
    groups = {}
    models = {"standard": (c["moving_p"], c["moving_p"]), "slow": (c["moving_p"], c["stopped_p"]),
              "deterministic": (0, 0)}
    # Fix gzip header for byte-identical raw files across output directories.
    with (folder / "trials.csv.gz").open("wb") as raw, gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as gz, io.TextIOWrapper(gz, newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(FIELDS)
        for length in c["lengths"]:
            for density in densities:
                cars = int(length * density)
                for model, (moving, stopped) in models.items():
                    for rep in range(1 if model == "deterministic" else c["seeds"]):
                        seed = c["seed_start"] + rep
                        cumulative = []
                        for clustered in (False, True):
                            travel, _ = engine.run(length, cars, c["vmax"], max(c["horizons"]), seed,
                                                  moving, stopped, clustered)
                            cumulative.append(np.concatenate(([0], np.cumsum(travel))))
                        for horizon in c["horizons"]:
                            for label, width in [("prefix", horizon), ("tail", c["tail"])]:
                                free, jam = (int(v[horizon]-v[horizon-width]) for v in cumulative)
                                area = length * width
                                diff = (free-jam) / area
                                writer.writerow([length, cars, str(density), model, seed, horizon, label, width,
                                                 free, jam, free/area, jam/area, diff])
                                groups.setdefault((length,str(density),horizon,label,model), []).append(diff)
    return groups


def resampled_means(values, draws, seed):
    rng = np.random.default_rng(seed)
    a = np.asarray(values)
    if len(a) == 1:
        return a
    # Bound temporary memory for larger custom replications.
    means = np.empty(draws)
    batch = max(1, min(512, 1000000 // len(a)))
    for start in range(0, draws, batch):
        stop = min(draws, start + batch)
        indices = rng.integers(len(a), size=(stop-start, len(a)))
        means[start:stop] = a[indices].mean(axis=1)
    return means


def analyze(c, groups, folder):
    summary = []
    for (length,density,horizon,window,model), values in groups.items():
        boot = resampled_means(values, c["bootstrap_draws"], c["bootstrap_seed"])
        lo, hi = np.quantile(boot, [.025,.975])
        summary.append(dict(length=length, density=density, horizon=horizon, window=window,
                            model=model, trajectories=len(values), mean=np.mean(values),
                            low=lo, high=hi, exceedance=np.mean(np.abs(values) > c["threshold"])))
    write_csv(folder/"summary.csv", list(summary[0]), summary)
    primary = []
    alpha = .05 / len(c["primary_lengths"])
    for length in c["primary_lengths"]:
        key = (length,str(Fraction(c["primary_density"])),max(c["horizons"]),"tail")
        a = np.asarray(groups[(*key,"slow")]) - np.asarray(groups[(*key,"standard")])
        boot = resampled_means(a,c["bootstrap_draws"],c["bootstrap_seed"])
        lo, hi = np.quantile(boot,[alpha,1-alpha])
        primary.append(dict(length=length, density=key[1], horizon=key[2], width=c["tail"],
                            seeds=len(a), effect=float(a.mean()), lower=float(lo), upper=float(hi),
                            threshold=c["threshold"], pass_lower=bool(lo > c["threshold"])))
    write_csv(folder/"primary.csv", list(primary[0]), primary)
    if all(r["pass_lower"] for r in primary):
        verdict = "supported_within_scope"
    elif any(r["pass_lower"] for r in primary):
        verdict = "partially_supported"
    elif all(r["upper"] < c["threshold"] for r in primary):
        verdict = "refuted_within_scope"
    else:
        verdict = "insufficient_evidence"
    result = dict(verdict=verdict, one_sided_alpha_per_length=alpha, comparisons=primary)
    (folder/"result.json").write_text(json.dumps(result,indent=2)+"\n")
    return summary, result


def main():
    from src.figures import make_figures
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=HERE/"experiment.json", help="JSON study design")
    parser.add_argument("--out", type=Path, required=True, help="new output directory")
    args = parser.parse_args()
    try:
        c = json.loads(args.config.read_text())
        densities = validate(c)
        if args.out.exists():
            raise ValueError("output directory already exists; choose a fresh path")
    except (ValueError, KeyError, TypeError, OSError, ZeroDivisionError) as exc:
        parser.error(str(exc))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.out.parent) as scratch:
        folder = Path(scratch)/"results"
        folder.mkdir()
        (folder/"config.json").write_text(json.dumps(c,indent=2)+"\n")
        engine = Ring()
        groups = sample(c,densities,folder,engine)
        summary,result = analyze(c,groups,folder)
        make_figures(c,summary,folder,engine)
        folder.rename(args.out)
    print(json.dumps(result,indent=2))


if __name__ == "__main__":
    main()
