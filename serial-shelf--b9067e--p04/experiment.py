"""Emit preregistered raw data to stdout. Progress/validation summary goes to stderr."""
import csv
import sys
from fractions import Fraction
from itertools import combinations
from control import compare
from shelf import analyze, layout


def main():
    writer = csv.writer(sys.stdout, lineterminator="\n")
    fields = [f"{name}_{target}_{metric}" for name in ("maximum", "corrected")
              for target in ("eligible_count", "label_endpoint") for metric in ("bias", "mse")]
    writer.writerow(["layout", "after", "gap", "eligible_count", "label_endpoint", "last_reserved_slot",
                     "k", "subsets", *fields, "count_mse_delta"])
    rows = visits = 0
    for g in (0, 1, 3, 6):
        for name, after in (("head", 0), ("middle", 6), ("tail", 12)):
            labels = layout(12, g, after)
            for k in range(1, 13):
                report, samples = compare(analyze, labels, k)
                est = report["estimators"]
                values = [est[e]["risk"][t][m] for e in ("maximum", "corrected")
                          for t in ("eligible_count", "label_endpoint") for m in ("bias", "mse")]
                delta = Fraction(values[5]) - Fraction(values[1])
                writer.writerow([name, after, g, len(labels), max(labels), 12 + g, k, samples,
                                 *values, str(delta)])
                rows += 1
                visits += samples
    cases = sub_visits = 0
    for n in range(1, 8):
        for subset in combinations(range(1, 8), n):
            for k in range(1, n + 1):
                _, samples = compare(analyze, list(subset), k)
                cases += 1
                sub_visits += samples
    checks = 0
    for n in range(1, 26):
        for k in range(1, n + 1):
            base = analyze(layout(n, 0, 0), k)["estimators"]
            shifted = analyze(layout(n, 4, 0), k)["estimators"]
            assert base["corrected"]["risk"]["eligible_count"]["bias"] == "0"
            for name, diff in (("maximum", 4), ("corrected", Fraction(4*(k+1), k))):
                assert Fraction(shifted[name]["mean"]) - Fraction(base[name]["mean"]) == diff
            checks += 1
    print(f"grid={rows} subset_visits={visits} | arbitrary_list_cases={cases} "
          f"subset_visits={sub_visits} | shift_and_unbiased_cases={checks} | exact agreement",
          file=sys.stderr)


if __name__ == "__main__":
    main()
