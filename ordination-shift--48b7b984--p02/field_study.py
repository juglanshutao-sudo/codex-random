"""Rebuild observed Iris distances and the synthetic loss witness using only local inputs."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

from experiment import dump_csv
from ordination import analyze, distances

BASE = Path(__file__).resolve().parent


def save_table(path, rows):
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def observed(out):
    with (BASE / "data/iris-measurements.csv").open() as file:
        samples = list(csv.DictReader(file))
    columns = ["sepal_length_cm", "sepal_width_cm", "petal_length_cm", "petal_width_cm"]
    # Integer tenths of cm preserve exact matches/ties before the ratio or square root.
    size = np.rint(np.array([[float(row[key]) for key in columns] for row in samples]) * 10).astype(int)
    assert size.shape == (150, 4)
    labels = [f"I{i:03d}" for i in range(1, len(size)+1)]
    differences = np.abs(size[:, None] - size[None, :]).sum(axis=2)
    totals = size.sum(axis=1)
    bray = differences / (totals[:, None] + totals)
    euclid = distances(size) / 10
    summary = []
    neighbors = []
    for metric, d in [("euclidean", euclid), ("bray_curtis", bray)]:
        dump_csv(out / f"iris_{metric}.csv", labels, d)
        for k in (2, len(size)-1):
            r = analyze(labels, d, k)
            for method in ("positive", "lingoes"):
                m = r[method]
                summary.append({"distance": metric, "k": k, "method": method, "c": r["c"],
                                "negative_mass": r["negative_mass_fraction"], "used_axes": m["used_axes"],
                                "split_eigenspace": m["split_eigenspace"], "correction_stress_raw": r["correction_stress_raw"],
                                "map_stress_raw": m["map_stress_raw"], "map_stress_corrected": m["map_stress_corrected"],
                                **m["neighbor_counts"]})
            for i, label in enumerate(labels):
                neighbors.append({"distance": metric, "k": k, "id": label, "raw": "|".join(r["raw_neighbors"][i]),
                                  "corrected": "|".join(r["target_neighbors"][i]),
                                  "positive_map": "|".join(r["positive"]["neighbors"][i]),
                                  "lingoes_map": "|".join(r["lingoes"]["neighbors"][i])})
    save_table(out / "iris-summary.csv", summary)
    save_table(out / "iris-neighbors.csv", neighbors)
    for row in summary:
        print(row["distance"], row["k"], row["method"], "raw/corrected stress",
              f"{row['map_stress_raw']:.8g}", f"{row['map_stress_corrected']:.8g}",
              "set counts", row["raw_to_method_target"], row["method_target_to_map"], row["raw_to_map"])
    assert not any(row["split_eigenspace"] for row in summary)
    assert all(row["map_stress_corrected"] < 1e-7 for row in summary
               if row["k"] == 149 and row["method"] == "lingoes")


def loss_witness(out):
    with (BASE / "data/grid.csv").open() as file:
        loss = next(r for r in csv.DictReader(file)
                    if r["k"] == "2" and r["split"] == "False" and int(r["lingoes_preserved"]) < int(r["positive_preserved"]))
    seed, weight = int(loss["seed"]), float(loss["ring_weight"])
    base = json.loads((BASE / "data/matrices.json").read_text())
    case = next(a for a in base["cases"] if a["seed"] == seed and a["ring_weight"] == weight)
    labels, d = base["labels"], np.array(case["distances"])
    orig = analyze(labels, d)
    permuted = analyze(labels[::-1], 3*d[::-1, ::-1])
    dump_csv(out / "loss.csv", labels, d)
    dump_csv(out / "loss-reversed-triple.csv", labels[::-1], 3*d[::-1, ::-1])
    for method in ("positive", "lingoes"):
        a, b = orig[method], permuted[method]
        assert not (a["split_eigenspace"] or b["split_eigenspace"])
        assert a["neighbor_counts"] == b["neighbor_counts"]
        for left, right in zip(a["neighbors"], reversed(b["neighbors"])):
            assert set(left) == set(right)
        for key in ("raw_neighbors", "target_neighbors"):
            assert [set(x) for x in orig[key]] == [set(x) for x in reversed(permuted[key])]
        np.testing.assert_allclose(np.array(b["map_distance"])[::-1, ::-1], 3*np.array(a["map_distance"]), atol=1e-12)
        np.testing.assert_allclose([b["map_stress_raw"], b["map_stress_corrected"]],
                                   [a["map_stress_raw"], a["map_stress_corrected"]], atol=1e-12)
    print("loss seed", seed, "ring weight", weight, "raw->map positive/lingoes",
          orig["positive"]["raw_neighbor_sets_preserved"], orig["lingoes"]["raw_neighbor_sets_preserved"])
    print("label raw/positive/lingoes")
    for label, raw, a, b in zip(labels, orig["raw_neighbors"], orig["positive"]["neighbors"], orig["lingoes"]["neighbors"]):
        print(label, *["|".join(s) for s in [raw, a, b]])
    print("reverse labels and triple all distances: both maps and neighbor sets verified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    observed(args.output)
    loss_witness(args.output)
