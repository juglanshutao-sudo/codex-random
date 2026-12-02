"""Reproduce the held-out adjudication comparison, with independent synthetic truth."""
import argparse
from collections import Counter, defaultdict
import csv
import math
from pathlib import Path
import random

from council import prepare, fit


CLASSES = ["brief", "letter", "memo"]
REGIMES = ["good", "confused", "adversarial", "copied"]
SEEDS = [17, 29, 61]


def generate(regime, seed, size=150):
    rng = random.Random(seed)
    truth = {f"obj-{i:03d}": rng.choices(range(3), [5, 3, 2])[0] for i in range(size)}
    picked = set()
    for k in range(3):
        picked.update(rng.sample([i for i, v in truth.items() if v == k], 4))
    votes = []
    for item, k in truth.items():
        present = {w for w in range(6) if rng.random() < 0.80}
        if not present:
            present.add(rng.randrange(6))
        shared = k if rng.random() < 0.56 else (k + rng.choice([1, 2])) % 3
        for w in sorted(present):
            target, fidelity = k, [0.91, 0.87, 0.82, 0.79, 0.76, 0.73][w]
            if regime == "confused":
                if w in (1, 2):
                    target = (k + 1) % 3
                elif w in (4, 5) and k == 2:
                    target = 1
            elif regime == "adversarial" and w in (1, 2, 3):
                target = (k + (2 if w == 3 else 1)) % 3
                fidelity = 0.88
            observed = target if rng.random() < fidelity else (target + rng.choice([1, 2])) % 3
            if regime == "copied" and w >= 2:
                observed = shared
            votes.append((item, f"reader-{w}", CLASSES[observed]))
    anchors = [(i, CLASSES[truth[i]]) for i in sorted(picked)]
    gold = {i: k for i, k in truth.items() if i not in picked}
    assert not set(gold).intersection(dict(anchors))
    return votes, anchors, gold


def metrics(rows):
    pair = Counter((r["truth"], r["decision"]) for r in rows)
    count = len(rows)
    f1 = []
    for label in CLASSES:
        denom = sum(n * ((a == label) + (b == label)) for (a, b), n in pair.items())
        f1.append(2 * pair[label, label] / denom if denom else 0)
    return {"n": count, "accuracy": sum(a == b for a, b in [(r["truth"], r["decision"]) for r in rows]) / count,
            "macro_f1": sum(f1) / 3, "nll": sum(-math.log(r["p_" + r["truth"]]) for r in rows) / count,
            "brier": sum(sum((r["p_" + c] - (c == r["truth"])) ** 2 for c in CLASSES) for r in rows) / count,
            "confident_wrong": sum(r["truth"] != r["decision"] and r["p_" + r["decision"]] >= .95 for r in rows)}


def write_table(path, rows):
    with open(path, "x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def run(directory):
    directory.mkdir()
    raw, runs, groups = [], [], defaultdict(list)
    for regime in REGIMES:
        for seed in SEEDS:
            votes, anchors, gold = generate(regime, seed)
            data = prepare(votes, anchors, CLASSES)
            model = fit(data)
            for method in ["plurality", "EM"]:
                sample = []
                for item, k in gold.items():
                    observed = data["votes"][item]
                    counts = Counter(observed.values())
                    probabilities = [(counts[c] + 1) / (len(observed) + 3) for c in CLASSES]
                    if method == "EM":
                        probabilities = model["posterior"][item]
                    decision = CLASSES[max(range(3), key=probabilities.__getitem__)]
                    sample.append(dict(regime=regime, seed=seed, method=method, item=item, truth=CLASSES[k],
                                       decision=decision, votes=" ".join(f"{w}={c}" for w, c in observed.items()),
                                       **dict(zip(["p_" + c for c in CLASSES], probabilities))))
                groups[regime, method].extend(sample)
                runs.append(dict(regime=regime, seed=seed, method=method, **metrics(sample),
                                 em_steps=model["iterations"] if method == "EM" else "",
                                 em_converged=model["converged"] if method == "EM" else ""))
                raw.extend(sample)
    write_table(directory / "predictions.csv", raw)
    write_table(directory / "runs.csv", runs)
    pooled = [dict(regime=regime, method=method, **metrics(rows)) for (regime, method), rows in groups.items()]
    write_table(directory / "pooled.csv", pooled)
    print(f"Recorded {len(raw)} predictions across {len(runs)} method-runs in {directory}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, help="new output directory")
    run(parser.parse_args().out)
