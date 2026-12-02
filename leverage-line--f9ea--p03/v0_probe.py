"""Exact numerical control for a coherent remote cluster in a nine-point calibration."""
import json
from fractions import Fraction
from itertools import combinations
from statistics import mean, median

D = Fraction
TRUTH = D(3, 2)
INTERCEPT = D(1, 2)
WORKING_X = [D(i, 4) for i in range(-4, 5)]
REMOTE_X = [D(8), D(9), D(10)]


def truth(x):
    return INTERCEPT + TRUTH * x


def sample(condition):
    points = [(x, truth(x)) for x in WORKING_X]
    for index, far in zip((1, 4, 7), REMOTE_X):
        x = far if condition in ("good", "bad") else WORKING_X[index]
        shift = -4 * far if condition in ("bad", "vertical") else D(0)
        points[index] = (x, truth(x) + shift)
    return points


def audit(points):
    cx, cy = map(mean, zip(*points))
    ols = sum((x - cx) * (y - cy) for x, y in points) / sum((x - cx) ** 2 for x, y in points)
    slopes = []
    incident = [[] for _ in points]
    for (i, (x1, y1)), (j, (x2, y2)) in combinations(enumerate(points), 2):
        slope = (y2 - y1) / (x2 - x1)
        slopes.append(slope)
        incident[i].append(slope)
        incident[j].append(slope)
    slopes.sort()
    return {
        "points": [[str(x), str(y)] for x, y in points],
        "true_signed_residuals": [str(y - truth(x)) for x, y in points],
        "n_pairs": len(slopes),
        "slopes_below_equal_above_truth": [sum(v < TRUTH for v in slopes),
                                           slopes.count(TRUTH),
                                           sum(v > TRUTH for v in slopes)],
        "middle_pair_slopes_rank_18_19": list(map(str, slopes[17:19])),
        "slope": {"OLS": str(ols),
                  "Theil–Sen": str(median(slopes)),
                  "Siegel": str(median(map(median, incident)))},
    }


if __name__ == "__main__":
    results = {cond: audit(sample(cond)) for cond in ("clean", "good", "vertical", "bad")}
    assert results["bad"]["true_signed_residuals"] == results["vertical"]["true_signed_residuals"]
    assert all(v == str(TRUTH) for v in results["good"]["slope"].values())
    assert results["bad"]["slopes_below_equal_above_truth"] == [21, 15, 0]
    assert results["bad"]["slope"]["Siegel"] == str(TRUTH)
    print(json.dumps(results, ensure_ascii=False, indent=2))
