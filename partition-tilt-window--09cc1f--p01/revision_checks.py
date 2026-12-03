"""Verify the literature example, normalizing constant and raw-data audit."""
import csv
import json
import math
import tempfile
from copy import deepcopy
from fractions import Fraction
from pathlib import Path

from analyze import analyze
from partitions import counts, integer_weights, unrank

ROOT = Path(__file__).resolve().parent


def paper_example():
    row = counts(10, 3)
    shapes = [unrank(row, 6, i) for i in range(row[3][6])]
    reference = [[1,1,1,1,1,1], [1,1,1,1,2], [1,1,1,3], [1,1,2,2],
                 [1,2,3], [2,2,2], [3,3]]
    assert sorted(shapes) == sorted(reference)
    assert unrank(counts(10, 10), 10, 26) == [1, 1, 3, 5]
    x = math.exp(-math.pi / math.sqrt(60))
    w = [a * x**r for r, a in enumerate(row[3])]
    assert max(w) == w[0] == 1 and max(w[1:]) < 1
    assert abs(w[6] / max(w[1:]) - 0.691047) < 1e-6
    exact = integer_weights(row[3], Fraction(2, 3))
    assert Fraction(exact[6], max(exact)) == Fraction(448, 729)
    return {"n":10, "k":3, "large":[4], "residual":6, "completions":shapes,
            "paper_rank_27_one_based": [1,1,3,5], "published_x":x, "w_0":w[0],
            "positive_only_max_w":max(w[1:]), "published_positive_only_gate_r6":w[6]/max(w[1:]),
            "full_support_gate_r6":w[6]/max(w), "positive_only_gate_r0":w[0]/max(w[1:]),
            "r0_possible_large_parts":[10], "exact_gate_r6_at_q_2_3":"448/729"}


def audit():
    with (ROOT / "evidence/raw.csv").open() as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        header = reader.fieldnames
    failures = {}
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        path = Path(tmp)
        for key, value in (("q","1/2"), ("position","6"), ("seed","1"), ("theory_p","0.5"),
                           ("k","257"), ("sample_ns","-1"), ("attempts","0"), ("missing",None),
                           ("duplicate",None)):
            altered = deepcopy(rows)
            if key == "missing":
                altered.pop()
            elif key == "duplicate":
                altered.append(altered[0])
            else:
                altered[0][key] = value
            with (path/"raw.csv").open("w", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=header)
                writer.writeheader()
                writer.writerows(altered)
            try:
                analyze(path)
            except ValueError as exc:
                failures[key] = str(exc)
            else:
                raise AssertionError(f"corrupt {key} accepted")
        # A permutation within the valid range must still be rejected.
        position = int(rows[0]["position"])
        rows[0]["position"] = str((position + 1) % 6)
        with (path/"raw.csv").open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=header)
            writer.writeheader()
            writer.writerows(rows)
        try:
            analyze(path)
        except ValueError as exc:
            failures["wrong_legal_position"] = str(exc)
        else:
            raise AssertionError("wrong legal position accepted")
    return failures


if __name__ == "__main__":
    print(json.dumps({"paper_example":paper_example(), "rejected_corruptions":audit()}, indent=2))
