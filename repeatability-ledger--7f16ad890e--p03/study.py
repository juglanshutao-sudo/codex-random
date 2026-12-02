"""Generate, replay or aggregate the pre-registered paired measurement study."""
import argparse
import csv
import gzip
import hashlib
import io
import json
import math
import platform
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import scipy

from agreement import ENDPOINTS, METHODS, Z, PartMoments, intervals

MU = 0.4
TRUE = np.array([MU - Z, MU + Z])


@dataclass(frozen=True)
class Scenario:
    code: int
    parts: int
    rho: float
    repeats: int | str


CASES = {
    "iid": Scenario(0, 48, 0.0, 5),
    "single": Scenario(1, 48, 0.8, 1),
    "balanced": Scenario(2, 48, 0.8, 5),
    "uneven": Scenario(3, 48, 0.8, "independent"),
    "informative": Scenario(4, 96, 0.8, "informative"),
    "duplicates": Scenario(5, 8, 1.0, 10),
}
DRAWS = 399
SEEDS = (73, 194)
TRIALS = 500
FIELDS = ["scenario", "seed", "trial", "pairs", "method", "endpoint", "point", "ci_low", "ci_high"]


def stream(seed, case, trial, channel):
    return np.random.default_rng(np.random.SeedSequence([seed, case.code, trial, channel]))


def sample(case, seed, trial):
    rng = stream(seed, case, trial, 0)
    g = case.parts
    u = rng.normal(size=g) * math.sqrt(case.rho)
    if case.repeats == "informative":
        m = np.where(u > 0, 8, 2)
    elif case.repeats == "independent":
        m = rng.choice([2, 8], size=g)
    else:
        m = np.full(g, case.repeats)
    ids = np.repeat(np.arange(g), m)
    d = MU + u[ids] + rng.normal(size=len(ids)) * math.sqrt(1 - case.rho)
    mid = 25 + rng.normal(size=g)[ids] * 2
    if case.rho != 1:
        mid += rng.normal(size=len(ids)) * 0.2
    # Both channels see the same changing workpiece level; only their difference enters the fit.
    return ids, mid + d / 2, mid - d / 2


def write_sample(path, data):
    ids, a, b = data
    seen = {}
    with path.open("w", newline="") as handle:
        out = csv.writer(handle)
        out.writerow(("part", "repeat", "A_um", "B_um"))
        for part, reading_a, reading_b in zip(ids, a, b):
            part = int(part)
            seen[part] = seen.get(part, 0) + 1
            out.writerow((part, seen[part], reading_a, reading_b))


def load_sample(path):
    with path.open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    if not rows or not {"part", "A_um", "B_um"}.issubset(rows[0]):
        raise ValueError("CSV must contain part, A_um and B_um columns and paired readings")
    # Use first-seen order internally so exported numeric IDs retain replay order.
    labels = {}
    ids, a, b = [], [], []
    for row in rows:
        part = row["part"]
        if not part or not part.strip():
            raise ValueError("part IDs must be nonempty")
        ids.append(labels.setdefault(part, len(labels)))
        a.append(float(row["A_um"]))
        b.append(float(row["B_um"]))
    return PartMoments.from_pairs(ids, a, b)


def summaries(records):
    """All estimators share trials. MCSE for contrasts uses trial-level pairing."""
    summary, contrasts = [], []
    for case, groups in records.items():
        for label, group in [*groups.items(), ("all", np.concatenate(list(groups.values())))]:
            truth = TRUE[None, None, :]
            hits = (group[:, :, :, 1] <= truth) & (truth <= group[:, :, :, 2])
            for k, method in enumerate(METHODS):
                for e, endpoint in enumerate(ENDPOINTS):
                    count = len(group)
                    p = hits[:, k, e].mean()
                    summary.append(dict(scenario=case, seed=label, method=method, endpoint=endpoint,
                                        trials=count, hits=int(hits[:, k, e].sum()), coverage=p,
                                        mcse=math.sqrt(p * (1 - p) / count),
                                        bias=(group[:,k,e,0] - TRUE[e]).mean(),
                                        mean_width=(group[:,k,e,2] - group[:,k,e,1]).mean()))
            for test, base in [(1,0), (2,1)]:
                diff = hits[:,test,:].astype(int) - hits[:,base,:].astype(int)
                for e, endpoint in enumerate(ENDPOINTS):
                    contrasts.append(dict(scenario=case, seed=label, endpoint=endpoint,
                                          method=METHODS[test], baseline=METHODS[base],
                                          difference=diff[:,e].mean(),
                                          paired_mcse=diff[:,e].std(ddof=1)/math.sqrt(len(group))))
    return summary, contrasts


def csv_rows(path, rows):
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def evaluate(out, trials, draws, seeds):
    if trials < 2 or draws < 2 or any(v < 0 for v in seeds) or len(seeds) != len(set(seeds)):
        raise ValueError("use at least two trials/draws and distinct nonnegative seeds")
    out.mkdir(parents=True, exist_ok=True)
    cases_result = {}
    with (out/"trials.csv.gz").open("wb") as file:
        with gzip.GzipFile(fileobj=file, filename="", mode="wb", mtime=0) as compressed:
            with io.TextIOWrapper(compressed, newline="") as handle:
                writer = csv.writer(handle)
                writer.writerow(FIELDS)
                for name, case in CASES.items():
                    groups = cases_result[name] = {}
                    for seed in seeds:
                        group = groups[seed] = np.empty((trials, len(METHODS), 2, 3))
                        for trial in range(trials):
                            data = sample(case, seed, trial)
                            parts = PartMoments.from_pairs(*data)
                            fit = intervals(parts, stream(seed, case, trial, 1), draws)
                            for k, method in enumerate(METHODS):
                                result = np.stack(fit[method], axis=-1)
                                group[trial,k] = result
                                for e, end in enumerate(ENDPOINTS):
                                    writer.writerow((name, seed, trial, len(data[0]), method, end, *result[e]))
    summary, contrasts = summaries(cases_result)
    csv_rows(out/"summary.csv", summary)
    csv_rows(out/"contrasts.csv", contrasts)
    write_sample(out/"sample.csv", sample(CASES["informative"], seeds[0], 0))
    manifest = dict(seeds=seeds, trials_per_seed=trials, bootstrap_draws=draws,
                    method_order=METHODS, endpoints_um=TRUE.tolist(), python=platform.python_version(),
                    numpy=np.__version__, scipy=scipy.__version__,
                    protocol_sha256=hashlib.sha256(Path(__file__).with_name("protocol.md").read_bytes()).hexdigest())
    (out/"run.json").write_text(json.dumps(manifest, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    run = sub.add_parser("run", help="reproduce the study")
    run.add_argument("--out", required=True, type=Path)
    run.add_argument("--trials", type=int, default=TRIALS)
    run.add_argument("--draws", type=int, default=DRAWS)
    run.add_argument("--seeds", type=int, nargs="+", default=SEEDS)
    gen = sub.add_parser("sample", help="reconstruct one simulated dataset")
    gen.add_argument("--scenario", choices=CASES, required=True)
    gen.add_argument("--seed", type=int, required=True)
    gen.add_argument("--trial", type=int, required=True)
    gen.add_argument("--out", type=Path, required=True)
    fit = sub.add_parser("analyze", help="estimate intervals for a paired CSV")
    fit.add_argument("file", type=Path)
    fit.add_argument("--seed", type=int, default=73)
    fit.add_argument("--draws", type=int, default=DRAWS)
    fit.add_argument("--replay-scenario", choices=CASES, help="use a study trial bootstrap stream")
    fit.add_argument("--trial", type=int, default=0)
    args = parser.parse_args()
    try:
        if args.action == "run":
            evaluate(args.out, args.trials, args.draws, args.seeds)
        elif args.action == "sample":
            write_sample(args.out, sample(CASES[args.scenario], args.seed, args.trial))
        else:
            rng = (stream(args.seed, CASES[args.replay_scenario], args.trial, 1)
                   if args.replay_scenario else np.random.default_rng(args.seed))
            result = intervals(load_sample(args.file), rng, args.draws)
            for method in METHODS:
                for i, endpoint in enumerate(ENDPOINTS):
                    point, low, high = result[method]
                    print(f"{method:14} {endpoint:5} {point[i]:.6f} [{low[i]:.6f}, {high[i]:.6f}] um")
    except (ValueError, OSError) as exc:
        parser.exit(2, f"Input error: {exc}\n")


if __name__ == "__main__":
    main()
