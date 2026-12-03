"""Independent rational-arithmetic covariance check for the two DC percentage gaps."""
import csv
from fractions import Fraction
import gzip
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def shares(people):
    females = [r for r in people if r["SEX"] == "2"]
    series = []
    for column in ["PWGTP", *[f"PWGTP{i}" for i in range(1, 81)]]:
        base = sum(int(row[column]) for row in people)
        count = sum(int(row[column]) for row in females)
        series.append(100 * Fraction(count, base))
    return series


def covariance(left, right):
    return sum((a - left[0]) * (b - right[0]) for a, b in zip(left[1:], right[1:])) / 20


def main():
    with gzip.open(ROOT / "examples/data/dc_person.csv.gz", "rt") as stream:
        adults = [row for row in csv.DictReader(stream) if int(row["AGEP"]) >= 18]
    young = shares([r for r in adults if 25 <= int(r["AGEP"]) <= 44])
    comparisons = [("25–44 minus all adults", adults),
                   ("25–44 minus 35–64", [r for r in adults if 35 <= int(r["AGEP"]) <= 64])]
    with (ROOT / "examples/dc_contrast_result/contrasts.csv").open(encoding="utf-8") as stream:
        actual = {r["contrast"]: r for r in csv.DictReader(stream)}
    report = []
    for label, people in comparisons:
        other = shares(people)
        var_sum = covariance(young, young) + covariance(other, other)
        cov = covariance(young, other)
        var = var_sum - 2 * cov
        gap = float(young[0] - other[0])
        se = math.sqrt(var)
        for name, value in [("difference_pp", gap), ("se_pp", se), ("moe90_pp", 1.645 * se)]:
            if not math.isclose(value, float(actual[label][name]), abs_tol=1e-12, rel_tol=0):
                raise ValueError(f"{label}: independent computation disagrees for {name}")
        report.append({"contrast": label, "difference_pp": gap, "covariance_pp_squared": float(cov),
                       "paired_se_pp": se, "paired_moe90_pp": 1.645*se,
                       "assumed_independent_se_pp": math.sqrt(var_sum)})
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
