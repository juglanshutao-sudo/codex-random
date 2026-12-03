"""Generate the paired simulation and validate every reported trajectory."""
import argparse
from collections import defaultdict
import csv
from itertools import product
import json
from pathlib import Path
import random

from phase import greedy, solve


def require(condition, message):
    if not condition:
        raise ValueError(message)


def count_coverage(truth, choices):
    require(len(truth) == len(choices), "coverage vectors differ in length")
    return sum(k in options for k, options in zip(truth, choices))


def check_witness(record, witness):
    p, v, e = (record[key] for key in ("period", "speed", "error"))
    x, labels, y, t = witness["angle"], witness["labels"], record["wrapped"], record["times"]
    require(len(x) == len(labels) == len(t) == len(y), "witness length mismatch")
    require(all(abs(a - (b + k * p)) <= e for a, b, k in zip(x, y, labels)), "witness violates noise bound")
    require(all(abs(a - b) <= v * (s - r) for a, b, r, s in zip(x, x[1:], t, t[1:])),
            "witness violates speed bound")
    require(all(x[i] == anchor for i, anchor in record["anchors"]), "witness violates anchor")


def oracle(record):
    """Enumerate turns, then check every pair of interval endpoints."""
    p, v, e = (record[key] for key in ("period", "speed", "error"))
    t, y, anchors = record["times"], record["wrapped"], dict(record["anchors"])
    j, anchor = next(iter(anchors.items()))
    wrap_choices = []
    for i, wrapped in enumerate(y):
        reach = v * abs(t[i] - t[j])
        # Deliberately loose bound using only the single pivot.
        radius = (abs(anchor) + reach + e + p) // p + 1
        choices = []
        for k in range(-radius, radius + 1):
            lo, hi = wrapped + k * p - e, wrapped + k * p + e
            if i in anchors:
                lo, hi = max(lo, anchors[i]), min(hi, anchors[i])
            if lo <= hi and lo <= anchor + reach and hi >= anchor - reach:
                choices.append((k, lo, hi))
        wrap_choices.append(choices)
    possible = [set() for _ in t]
    for row in product(*wrap_choices):
        if all(lo - other_hi <= v * abs(t[i] - t[j])
               for i, (_, lo, _) in enumerate(row)
               for j, (_, _, other_hi) in enumerate(row)):
            for values, (k, _, _) in zip(possible, row):
                values.add(k)
    return [sorted(s) for s in possible]


def small_checks():
    rng = random.Random(720461)
    counts = defaultdict(int)
    for _ in range(640):
        n = rng.randint(2, 5)
        t = [0]
        for _ in range(n - 1):
            t.append(t[-1] + rng.randint(1, 2))
        p = rng.randint(5, 12)
        indices = rng.sample(range(n), rng.randint(1, min(n, 2)))
        data = dict(period=p, speed=rng.randint(0, 5), error=rng.randint(0, (p - 1) // 2),
                    times=t, wrapped=[rng.randrange(p) for _ in t],
                    anchors=[[i, rng.randint(-p, p)] for i in indices])
        result = solve(data)
        require(result["labels"] == oracle(data), f"oracle disagreement for {data}")
        for witness in result["witnesses"]:
            check_witness(data, witness)
        if result["status"] == "ambiguous":
            require(result["witnesses"][0]["labels"] != result["witnesses"][1]["labels"],
                    "ambiguity witnesses coincide")
        counts[result["status"]] += 1
    return dict(sorted(counts.items()))


def track(seed):
    rng = random.Random(seed)
    angle = [rng.randint(-3, 3)]
    velocities = [rng.choice((-1, 1)) * rng.randint(4, 8) for _ in range(6)]
    for v in velocities:
        for _ in range(6):
            angle.append(angle[-1] + v)
    noise = [rng.randint(-2, 2) for _ in angle]
    return angle, noise


def paired_trials():
    for seed in range(811, 835):
        angle, noise = track(seed)
        for cadence, t in [
            ("dense", list(range(37))),
            ("dropouts", [i for i in range(37) if i not in (6, 7, 8, 17, 18, 19, 20, 29, 30, 31)])
        ]:
            for error in (0, 2):
                raw = [angle[i] + (noise[i] if error else 0) for i in t]
                for anchor_mode, positions in [("start", [0]), ("ends", [0, 36]),
                                               ("quarters", [0, 9, 16, 27, 36])]:
                    record = dict(period=32, speed=8, error=error, times=t,
                                  wrapped=[z % 32 for z in raw],
                                  anchors=[[t.index(i), angle[i]] for i in positions])
                    truth = [z // 32 for z in raw]
                    result = solve(record)
                    baseline = greedy(record)
                    for w in result["witnesses"]:
                        check_witness(record, w)
                    covered = count_coverage(truth, result["labels"])
                    require(covered == len(truth), f"coverage failed for seed {seed}, {cadence}, {error}, {anchor_mode}")
                    yield dict(seed=seed, cadence=cadence, error=error, anchors=anchor_mode,
                               input=record, true_angles=[angle[i] for i in t], true_labels=truth,
                               greedy_labels=baseline, feasible_labels=result["labels"], true_in_set=covered,
                               unique_samples=sum(len(s) == 1 for s in result["labels"]),
                               greedy_wrong=sum(a != b for a, b in zip(baseline, truth)),
                               unique_record=int(result["status"] == "unique"))


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--out", type=Path, default=Path(__file__).parent / "evidence")
    out = args.parse_args().out
    out.mkdir(parents=True, exist_ok=True)
    rows = list(paired_trials())
    with (out / "trials.jsonl").open("w", encoding="utf-8") as f:
        for row in rows:
            print(json.dumps(row, separators=(",", ":")), file=f)
    groups = defaultdict(list)
    for row in rows:
        groups[row["cadence"], row["error"], row["anchors"]].append(row)
    with (out / "summary.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["cadence", "error", "anchors", "records", "samples", "true_in_set",
                         "unique_samples", "unique_records", "greedy_wrong_samples"])
        for key, batch in groups.items():
            total = sum(len(r["true_labels"]) for r in batch)
            writer.writerow([*key, len(batch), total, sum(r["true_in_set"] for r in batch),
                             sum(r["unique_samples"] for r in batch),
                             sum(r["unique_record"] for r in batch), sum(r["greedy_wrong"] for r in batch)])
    checked = small_checks()
    summary = {"experiment_records": len(rows), "oracle_seed": 720461, "oracle_results": checked}
    for file in sorted((Path(__file__).parent / "examples").glob("*.json")):
        record = json.loads(file.read_text())
        result = solve(record)
        result["greedy_labels"] = greedy(record)
        for w in result["witnesses"]:
            check_witness(record, w)
        summary[file.stem] = result
    (out / "checks.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f'{len(rows)} paired trials, {sum(checked.values())} oracle comparisons: {checked}')


if __name__ == "__main__":
    main()
