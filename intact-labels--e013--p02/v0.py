"""Small direct oracle, using only the Python standard library."""
import csv
import itertools
import json
import math
from pathlib import Path


def assignments(n):
    return itertools.combinations(range(n), n // 2)


def differences(values):
    half = len(values) // 2
    for group in assignments(len(values)):
        included = set(group)
        signed = (v if i in included else -v for i, v in enumerate(values))
        yield group, math.fsum(signed) / half


def tail(values, observed):
    span = max(values) - min(values)
    tolerance = 16 * math.ulp(float(span)) if span else 0
    return sum(abs(stat) >= abs(observed) - tolerance for _, stat in differences(values))


def main():
    out = Path("evidence/v0")
    clusters = list(range(8))
    people = [float(i) for i in range(16)]
    means = [(a+b)/2 for a, b in zip(people[::2], people[1::2])]
    with (out / "assignments.csv").open("w", newline="") as stream:
        csvout = csv.writer(stream)
        csvout.writerow(["treated_clusters_zero_based", "difference"])
        csvout.writerows((" ".join(map(str, ids)), stat) for ids, stat in differences(means))
    obs = dict(differences(means))[(0, 1, 2, 3)]
    result = {
        "people": people, "observation": obs,
        "extreme_cluster": tail(means, obs), "cluster_total": math.comb(8, 4),
        "extreme_person": tail(people, obs), "person_total": math.comb(16, 8),
        "constant_cluster_extreme": tail([3.0] * 8, 0),
        "constant_person_extreme": tail([3.0] * 16, 0),
        "singleton_spaces_match": list(differences(clusters)) == list(differences([float(i) for i in clusters]))
    }
    assert obs == -8 and result["extreme_cluster"] == result["extreme_person"] == 2
    assert result["constant_cluster_extreme"] == 70 and result["constant_person_extreme"] == 12870
    assert result["singleton_spaces_match"]
    (out / "known_answer.json").write_text(json.dumps(result, indent=2) + "\n")
    print("V0 passed: extreme 2/70, 2/12870; constant 70/70, 12870/12870; singleton matches.")


if __name__ == "__main__":
    main()
