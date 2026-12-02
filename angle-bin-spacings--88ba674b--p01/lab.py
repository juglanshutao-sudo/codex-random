"""Calibrate the Greenwood circular spacing statistic against two null models."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import shutil
import tempfile

import numpy as np

from spacings import gaps, quantize, score, tails, wilson

ALPHA = .05
BATCH = 256
METHODS = ("continuous", "matched_conservative", "matched_randomized")
LAWS = ("uniform", "bimodal")
STREAM = {"continuous": 1, "rounded": 2, "uniform": 3, "bimodal": 4,
          "peak": 5, "uniform_tie": 6, "bimodal_tie": 7}


def stream(seed, n, k, name):
    sequence = np.random.SeedSequence([seed, n, k, STREAM[name]])
    return np.random.Generator(np.random.PCG64(sequence))


def reference(seed, n, k, count, rounded):
    rng = stream(seed, n, k, "rounded" if rounded else "continuous")
    result = []
    for start in range(0, count, BATCH):
        turns = rng.random((min(BATCH, count - start), n))
        values, period = (quantize(turns, k), k) if rounded else (turns, 1.)
        result.append(score(values, period))
    return np.sort(np.concatenate(result))


def probabilities(continuous, rounded, numerator, k, u):
    # The continuous reference and sample must both be expressed in turns squared.
    pc, _ = tails(continuous, numerator / k**2, u)
    mc, mr = tails(rounded, numerator, u)
    return dict(zip(METHODS, (pc, mc, mr)))


def json_file(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
                    encoding="utf-8")


def signature(continuous, rounded):
    digest = hashlib.sha256()
    digest.update(continuous.astype("<f8", copy=False).tobytes())
    digest.update(rounded.astype("<i8", copy=False).tobytes())
    return digest.hexdigest()


def evaluate(law, seed, n, k, trials, continuous, rounded):
    rng = stream(seed, n, k, law)
    peak = stream(seed, n, k, "peak")
    tie = stream(seed, n, k, law + "_tie")
    raw = np.empty(trials, dtype=np.int64)
    counts = {key: 0 for key in METHODS}
    case = None
    for start in range(0, trials, BATCH):
        size = min(BATCH, trials - start)
        shape = (size, n)
        if law == "uniform":
            turns = rng.random(shape)
        else:
            noise = rng.vonmises(0, 8, size=shape) / (2*np.pi)
            turns = noise + .5 * (peak.random(shape) < .5)
        ticks = quantize(turns, k)
        numerators = score(ticks, k)
        raw[start:start + size] = numerators
        u = tie.random(size)
        p = probabilities(continuous, rounded, numerators, k, u)
        for key in METHODS:
            counts[key] += int(np.count_nonzero(p[key] <= ALPHA))
        if law == "uniform" and case is None:
            hits = np.flatnonzero((p["continuous"] <= ALPHA) & (p["matched_conservative"] > ALPHA))
            if hits.size:
                i = int(hits[0])
                case = {"law": law, "seed": seed, "n": n, "k": k, "row": start + i,
                        "reference_sha256": signature(continuous, rounded),
                        "ticks": ticks[i].tolist(), "u": float(u[i]),
                        "p": {key: float(p[key][i]) for key in METHODS}}
    rows = []
    for method, count in counts.items():
        lo, hi = wilson(count, trials)
        rows.append(dict(n=n, k=k, law=law, method=method, reject=count, trials=trials,
                         rate=count/trials, wilson_low=lo, wilson_high=hi))
    return raw, rows, case


def experiment(args, out):
    laws = LAWS if args.law == "both" else (args.law,)
    json_file(out/"design.json", {"seed": args.seed, "n": args.n, "k": args.k,
                                  "calibration_per_null": args.cal, "trials_per_law": args.trials,
                                  "laws": list(laws), "alpha": ALPHA, "bimodal_kappa": 8,
                                  "batch": BATCH, "numpy": np.__version__, "rng": "PCG64"})
    summaries = []
    for n in args.n:
        for k in args.k:
            continuous = reference(args.seed, n, k, args.cal, False)
            rounded = reference(args.seed, n, k, args.cal, True)
            data = {"continuous_null": continuous, "rounded_null": rounded}
            for law in laws:
                nums, rows, case = evaluate(law, args.seed, n, k, args.trials, continuous, rounded)
                data[law] = nums
                summaries.extend(rows)
                if case:
                    json_file(out/f"case-n{n}-k{k}.json", case)
            np.savez_compressed(out/f"n{n}-k{k}.npz", **data)
    with (out/"summary.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summaries[0]))
        writer.writeheader()
        writer.writerows(summaries)


def replay(path):
    case = json.loads(path.read_text(encoding="utf-8"))
    n, k, seed, row = (case[key] for key in ("n", "k", "seed", "row"))
    law = case["law"]
    if law != "uniform" or type(row) is not int or row < 0:
        raise ValueError("expected a recorded uniform trial with a nonnegative row")
    ticks = np.asarray(case["ticks"])
    if ticks.shape != (n,) or ticks.dtype.kind not in "iu" or np.any((ticks < 0) | (ticks >= k)):
        raise ValueError("ticks must be n integer indices in [0,k)")
    design = json.loads((path.parent/"design.json").read_text())
    if (n not in design["n"] or k not in design["k"] or seed != design["seed"]
            or row >= design["trials_per_law"]):
        raise ValueError("case differs from saved design")
    rng = stream(seed, n, k, law)
    rng.bit_generator.advance(row * n)
    expected_ticks = quantize(rng.random(n), k)
    tie = stream(seed, n, k, law + "_tie")
    tie.bit_generator.advance(row)
    u = tie.random()
    if not np.array_equal(ticks, expected_ticks) or u != case["u"]:
        raise ValueError("ticks or tie draw differs from seeded trial")
    num = int(score(ticks, k))
    with np.load(path.parent/f"n{n}-k{k}.npz", allow_pickle=False) as raw:
        continuous, rounded = raw["continuous_null"], raw["rounded_null"]
        if signature(continuous, rounded) != case["reference_sha256"] or num != raw[law][row]:
            raise ValueError("calibration or trial score differs from saved run")
        p = {key: float(v) for key, v in probabilities(continuous, rounded, num, k, u).items()}
        if p != case["p"]:
            raise ValueError("recomputed p values disagree with saved case")
    return {**case, "p": p, "gaps": gaps(ticks, k).tolist(), "numerator": num,
            "turns_squared": num/k**2, "reject": {key: v <= ALPHA for key,v in p.items()}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    run = sub.add_parser("run", help="generate a fresh complete experimental directory")
    run.add_argument("--n", nargs="+", type=int, default=[12, 48, 96], help="sample sizes")
    run.add_argument("--k", nargs="+", type=int, default=[8, 36, 360], help="equal ticks per turn")
    run.add_argument("--seed", type=int, default=20261202)
    run.add_argument("--cal", type=int, default=10000, help="replicates for each null")
    run.add_argument("--trials", type=int, default=4000, help="trials for each law")
    run.add_argument("--law", choices=(*LAWS, "both"), default="both")
    run.add_argument("--out", required=True, type=Path, help="new directory in an existing parent")
    sub.add_parser("replay", help="verify a recorded discordant uniform sample").add_argument("case", type=Path)
    args = parser.parse_args()
    try:
        if args.cmd == "replay":
            print(json.dumps(replay(args.case), indent=2))
            return
        if not (all(2 <= n <= 2000 for n in args.n) and all(2 <= k <= 100000 for k in args.k)):
            raise ValueError("require 2≤n≤2000 and 2≤k≤100000")
        if len(set(args.n)) != len(args.n) or len(set(args.k)) != len(args.k):
            raise ValueError("grid values must be distinct")
        if not (0 <= args.seed < 2**32 and 1 <= args.cal <= 1000000 and 1 <= args.trials <= 1000000):
            raise ValueError("require uint32 seed and 1..1000000 replicates")
        if args.out.exists() or not args.out.parent.is_dir():
            raise ValueError("choose a new output directory with an existing parent")
        staged = Path(tempfile.mkdtemp(prefix=".spacing-", dir=args.out.parent))
        try:
            experiment(args, staged)
            staged.rename(args.out)
        finally:
            if staged.exists():
                shutil.rmtree(staged)
        print(f"{args.out / 'summary.csv'} · {len(args.n)*len(args.k)} cells")
    except (ValueError, OSError, KeyError, IndexError, TypeError) as error:
        parser.exit(2, f"error: {error}\n")


if __name__ == "__main__":
    main()
