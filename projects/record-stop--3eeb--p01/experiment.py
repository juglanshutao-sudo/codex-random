"""Generate or byte-verify the preregistered experiment."""
import argparse
import csv
import io
import json
import random
from collections import Counter
from fractions import Fraction
from pathlib import Path

from secretary import POLICIES, exact, select

PROFILES = {"A": (3, 3, 3, 3), "B": (6, 3, 2, 1), "C": (1, 2, 3, 6)}
ORDERS = {"uniform": (1, 1, 1, 1), "high_early": (1, 2, 3, 4), "low_early": (4, 3, 2, 1)}
SEEDS = (71, 149, 367, 809)
TRIALS = 2500


def effective_seed(profile_index, order_index, base_seed):
    return 100000 * profile_index + 10000 * order_index + base_seed


def sample(counts, weights, rng):
    pool = list(counts)
    ranks = []
    # No replacement; each person has their grade's per-person weight.
    for _ in range(sum(counts)):
        ticket = rng.randrange(sum(w * c for w, c in zip(weights, pool)))
        for rank, (weight, count) in enumerate(zip(weights, pool)):
            ticket -= weight * count
            if ticket < 0:
                pool[rank] -= 1
                ranks.append(rank)
                break
    priorities = list(range(len(ranks)))
    rng.shuffle(priorities)
    return list(zip(ranks, priorities))


def stringify(rows):
    output = io.StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerows(rows)
    return output.getvalue()


def run():
    exact_rows = [["profile", "order", "skip", "policy", "success_fraction", "success_decimal"]]
    hist_rows = [["profile", "order", "seed", *[f"mask{i}" for i in range(8)]]]
    trials = [["profile", "order", "seed", "outcome_masks_in_trial_order"]]
    primary, diagnostics = {}, []
    for pi, (profile, counts) in enumerate(PROFILES.items()):
        for oi, (order, weights) in enumerate(ORDERS.items()):
            primary[profile, order] = {}
            for skip in range(12) if order == "uniform" else (4,):
                for policy in POLICIES:
                    p = exact(counts, weights, skip, policy)
                    exact_rows.append([profile, order, skip, policy, p, f"{float(p):.9f}"])
                    if skip == 4:
                        primary[profile, order][policy] = p
            totals = Counter()
            for seed in SEEDS:
                rng = random.Random(effective_seed(pi, oi, seed))
                masks = []
                for _ in range(TRIALS):
                    stream = sample(counts, weights, rng)
                    mask = 0
                    for bit, policy in enumerate(POLICIES):
                        i = select(stream, 4, policy)
                        if i is not None and stream[i][0] == len(counts) - 1:
                            mask |= 1 << bit
                    masks.append(mask)
                joint = Counter(masks)
                totals.update(joint)
                hist_rows.append([profile, order, seed, *[joint[i] for i in range(8)]])
                trials.append([profile, order, seed, "".join(map(str, masks))])
            for bit, policy in enumerate(POLICIES):
                observed = sum(count for m, count in totals.items() if m & (1 << bit))
                frequency = Fraction(observed, TRIALS * len(SEEDS))
                error = abs(frequency - primary[profile, order][policy])
                diagnostics.append(dict(profile=profile, order=order, policy=policy,
                                        successes=observed, absolute_error=float(error),
                                        alert=error > Fraction(35, 1000)))
    differences = []
    for profile in ("A", "C"):
        p = primary[profile, "uniform"]
        for baseline, threshold in (("strict", Fraction(1, 10)), ("random", Fraction(1, 50))):
            delta = p["weak"] - p[baseline]
            differences.append(dict(profile=profile, comparator=baseline, delta=str(delta),
                                    threshold=str(threshold), passed=delta >= threshold))
    summary = dict(hypothesis="supported" if all(d["passed"] for d in differences) else "refuted",
                   tests=differences, simulations=diagnostics)
    return {"exact.csv": stringify(exact_rows), "paired.csv": stringify(hist_rows),
            "trials.csv": stringify(trials),
            "summary.json": json.dumps(summary, indent=2, ensure_ascii=False) + "\n"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("evidence"))
    parser.add_argument("--verify", action="store_true", help="compare to existing files; write nothing")
    args = parser.parse_args()
    outputs = run()
    if not args.verify:
        args.out.mkdir(exist_ok=True, parents=True)
    for name, content in outputs.items():
        path = args.out / name
        if args.verify:
            if not path.is_file() or path.read_bytes() != content.encode("utf-8"):
                parser.exit(1, f"mismatch: {name}\n")
        else:
            path.write_bytes(content.encode("utf-8"))
    print(("Verified" if args.verify else "Generated"), ", ".join(outputs))
    print("H:", json.loads(outputs["summary.json"])["hypothesis"])


if __name__ == "__main__":
    main()
