"""Independent marginal-mean check against projection for the preregistered oracle."""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from braid import contrast_weights, dot, schedule


def main():
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["k", "design", "predicted", "marginal_bias", "ols_omitted_bias", "ols_adjusted_bias"])
    for k in (4, 5):
        for design in ("cyclic", "williams"):
            cells = [(s, p, t, row[p-1] if p else -1)
                     for s, row in enumerate(schedule(k, design)) for p, t in enumerate(row)]
            y = [2*s + .2*p + 1.5*t/(k-1) + (prev == k-1) for s,p,t,prev in cells]
            means = []
            for label in (0, k-1):
                group = [value for value, (_, _, t, _) in zip(y, cells) if t == label]
                means.append(sum(group)/len(group))
            predicted = -(1 if design == "williams" else k-1)/k
            marginal = means[1]-means[0]-1.5
            omitted, adjusted = [dot(contrast_weights(cells, k, flag), y)-1.5 for flag in (False, True)]
            if max(abs(marginal-predicted), abs(omitted-predicted), abs(adjusted)) > 1e-9:
                raise ArithmeticError("complete-data oracle failed")
            writer.writerow([k, design, predicted, marginal, omitted, adjusted])


if __name__ == "__main__":
    main()
