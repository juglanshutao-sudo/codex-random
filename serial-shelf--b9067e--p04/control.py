"""Independent oracle: visit unordered samples and accumulate *individual* errors."""
from collections import Counter
from fractions import Fraction
from itertools import combinations


def enumerate_cases(labels, k):
    counts = Counter()
    quantity = len(labels)
    endpoint = max(labels)
    errors = {(name, target): [0, 0] for name in ("maximum", "corrected")
              for target in ("eligible_count", "label_endpoint")}
    samples = 0
    for selection in combinations(labels, k):
        m = max(selection)
        counts[m] += 1
        samples += 1
        # Accumulate in units of 1/k. This reformulation uses M+(M-k)/k.
        for name, scaled in (("maximum", k * m), ("corrected", k * m + m - k)):
            for target, truth in (("eligible_count", quantity), ("label_endpoint", endpoint)):
                diff = scaled - k * truth
                sums = errors[name, target]
                sums[0] += diff
                sums[1] += diff * diff
    risks = {pair: {"bias": str(Fraction(error, samples * k)),
                    "mse": str(Fraction(squared, samples * k * k))}
             for pair, (error, squared) in errors.items()}
    return samples, counts, risks


def compare(analytic, labels, k):
    total, counts, risks = enumerate_cases(labels, k)
    result = analytic(labels, k)
    assert result["total_subsets"] == total, (labels, k, "subset count")
    assert {row["maximum"]: (row["subsets"], row["probability"]) for row in result["law"]} == {
        m: (v, str(Fraction(v, total))) for m, v in counts.items()}, (labels, k, "law")
    for (name, target), expected in risks.items():
        assert result["estimators"][name]["risk"][target] == expected, (labels, k, name, target)
    return result, total
