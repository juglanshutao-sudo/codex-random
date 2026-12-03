"""Rebuild the preregistered synthetic matrices, grid and selected 2D witness."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

from ordination import analyze, distances


def matrix_pair(seed):
    rng = np.random.default_rng(seed)
    euclid = distances(rng.normal(size=(8, 3)))
    weights = rng.uniform(0.4, 1.6, 8)
    positions = np.r_[0., weights[:-1].cumsum()]
    around = np.abs(positions[:, None] - positions)
    ring = np.minimum(around, weights.sum() - around)
    return euclid / euclid.max(), ring / ring.max()


def dump_csv(path, labels, d):
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["sample", *labels])
        for label, row in zip(labels, d):
            writer.writerow([label, *row])


def grid(out):
    out.mkdir(parents=True, exist_ok=True)
    labels = list("ABCDEFGH")
    triangle = distances(np.array([[0, 0], [3, 0], [0, 4]]))
    cycle = np.array([[0, 1, 2, 1], [1, 0, 1, 2], [2, 1, 0, 1], [1, 2, 1, 0]])
    tetra = 1 - np.eye(4)
    dump_csv(out / "triangle.csv", labels[:3], triangle)
    dump_csv(out / "cycle.csv", labels[:4], cycle)
    dump_csv(out / "tetrahedron.csv", labels[:4], tetra)
    rows = []
    cases = []
    witness = None
    for seed in range(32):
        euclid, ring = matrix_pair(seed)
        for w in [0., .25, .5, .75, 1.]:
            matrix = (1-w) * euclid + w * ring
            cases.append({"seed": seed, "ring_weight": w, "distances": matrix.tolist()})
            for k in [1, 2, 3, 7]:
                r = analyze(labels, matrix, k)
                a, b = r["positive"], r["lingoes"]
                row = {"seed": seed, "ring_weight": w, "k": k, "negative_mass": r["negative_mass_fraction"],
                       "c": r["c"], "correction_stress": r["correction_stress_raw"],
                       "positive_raw": a["map_stress_raw"], "lingoes_raw": b["map_stress_raw"],
                       "lingoes_target": b["map_stress_target"], "lingoes_full_target": b["full_stress_target"],
                       "positive_preserved": a["raw_neighbor_sets_preserved"],
                       "lingoes_preserved": b["raw_neighbor_sets_preserved"],
                       "split": a["split_eigenspace"] or b["split_eigenspace"]}
                row["positive_corrected"] = a["map_stress_corrected"]
                row["lingoes_corrected"] = b["map_stress_corrected"]
                for name, result in (("positive", a), ("lingoes", b)):
                    for transition, count in result["neighbor_counts"].items():
                        row[f"{name}_{transition}"] = count
                rows.append(row)
                if (witness is None and k == 2 and not row["split"]
                        and row["positive_preserved"] != row["lingoes_preserved"]):
                    witness = (seed, w, matrix, r)
    with (out / "grid.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    (out / "matrices.json").write_text(json.dumps({"labels": labels, "cases": cases}, separators=(",", ":")) + "\n")
    if witness:
        seed, w, matrix, r = witness
        dump_csv(out / "witness.csv", labels, matrix)
        print(f"first 2D changed count: seed={seed} ring_weight={w}")
    print("k   usable    stress better/equal/worse    neighbor count better/equal/worse")
    for k in [1, 2, 3, 7]:
        subset = [r for r in rows if r["k"] == k and not r["split"]]
        delta = np.array([r["lingoes_raw"] - r["positive_raw"] for r in subset])
        gain = np.array([r["lingoes_preserved"] - r["positive_preserved"] for r in subset])
        print(k, len(subset), [int((delta < -1e-10).sum()), int((abs(delta) <= 1e-10).sum()), int((delta > 1e-10).sum())],
              [int((gain > 0).sum()), int((gain == 0).sum()), int((gain < 0).sum())])
    print("worst all-axis corrected target stress", max(r["lingoes_full_target"] for r in rows))
    print("negative mass fraction range", min(r["negative_mass"] for r in rows), max(r["negative_mass"] for r in rows))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    grid(parser.parse_args().out)
