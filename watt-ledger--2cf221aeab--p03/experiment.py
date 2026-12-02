"""The finite catalogue, long-run cases and reproducible exact observations."""
import csv
import itertools
import json
from collections import Counter
from fractions import Fraction
from pathlib import Path

from ledger import offline, online, prepare, replay
from probe import oracle


def solve(rows, with_offline=True, trace=False):
    scale, shares = prepare(rows)
    runs = {}
    for method, carry in (("hamilton", False), ("debt", True)):
        runs[method] = replay(shares, scale, online(shares, scale, carry), trace)
    if with_offline:
        optimum, path, visits = offline(shares, scale)
        runs["offline"] = replay(shares, scale, path, trace)
        assert str(optimum) == runs["offline"]["peak_Wh"]
        runs["offline"]["transitions"] = visits
    return runs


def experiment(dest):
    """Create the raw observations last summarized in report.json."""
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    options = [[a, b, 4-a-b] for a in range(5) for b in range(5-a)]
    histogram, largest, example = Counter(), Fraction(-1), None
    matches = 0
    with (dest / "domain.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["t1", "t2", "t3", "hamilton_peak", "debt_peak", "offline_peak", "oracle_peak"])
        for ids in itertools.product(range(len(options)), repeat=3):
            rows = [options[i] for i in ids]
            runs = solve(rows)
            exact = oracle(rows)
            peaks = [Fraction(run["peak_Wh"]) for run in runs.values()]
            if exact != peaks[2]:
                raise RuntimeError(f"DP/oracle disagreement on {ids}")
            matches += 1
            gap = peaks[1] - exact
            histogram[str(gap)] += 1
            writer.writerow([*ids, *peaks, exact])
            if gap > largest:
                largest = gap
                example = {"weights": rows, "runs": solve(rows, trace=True)}
    cases = {"51_49": [[51, 49]] * 100,
             "equal_ties": [[1, 1, 1]] * 12,
             "single": [[7]] * 9,
             "outage": [[1, 5, 2], [0, 1, 0], [3, 2, 0]] * 6,
             "changing": [[2, 1, 1], [1, 4, 0], [5, 2, 3], [0, 2, 1]] * 4}
    summaries = {key: {"weights": rows, "runs": solve(rows)} for key, rows in cases.items()}
    h2 = summaries["51_49"]["runs"]
    report = {"domain_rows": options, "domain_size": matches, "oracle_matches": matches,
              "gap_histogram_Wh": dict(sorted(histogram.items())), "largest_gap_Wh": str(largest),
              "H1_equal_on_domain": largest == 0, "largest_gap_witness": example,
              "cases": summaries, "H2_below_half": Fraction(h2["debt"]["peak_Wh"]) * 2
                                                  < Fraction(h2["hamilton"]["peak_Wh"])}
    (dest / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    return report
