"""Post-review diagnostics. Each mode writes one CSV to stdout."""
import argparse
import csv
import itertools
import sys
from collections import Counter
from fractions import Fraction
from math import comb
from time import perf_counter

from canopy import curve, expectation, rank_chances, richness_counts
from experiment import DEPTHS, SCENARIOS
from run import ROOT, number, rational, read_counts


def odds(writer):
    with (ROOT/"evidence/registered/summary.csv").open() as stream:
        observed = {(r["scenario"], int(r["depth"])): r for r in csv.DictReader(stream)}
    writer.writerow(("scenario", "depth", "p_lt", "p_eq", "p_gt", "fraction_lt", "fraction_eq",
                     "fraction_gt", "mc_count_lt", "mc_count_eq", "mc_count_gt"))
    for scenario in SCENARIOS:
        a, b = read_counts(ROOT/"data"/f"{scenario}.csv").values()
        for m in DEPTHS:
            probabilities = rank_chances(a, b, m)
            assert sum(probabilities) == 1
            row = observed[scenario, m]
            writer.writerow((scenario, m, *map(number, probabilities), *map(rational, probabilities),
                             row["draw_a_lt_b"], row["draw_equal"], row["draw_a_gt_b"]))


def labelled_histogram(counts, m):
    labels = [i for i, n in enumerate(counts) for _ in range(n)]
    return Counter(len(set(draw)) for draw in itertools.combinations(labels, m))


def witness(writer):
    a, b = read_counts(ROOT/"examples/two_crossings.csv").values()
    writer.writerow(("depth", "subsets_per_table", "mean_a", "mean_b", "delta", "p_lt", "p_eq", "p_gt"))
    for m in range(17):
        ha, hb = labelled_histogram(a, m), labelled_histogram(b, m)
        assert ha == richness_counts(a, m) and hb == richness_counts(b, m)
        means = [Fraction(sum(k*n for k, n in h.items()), sum(h.values())) for h in (ha, hb)]
        assert means == [expectation(a, m), expectation(b, m)]
        trinary = Counter()
        for ka, na in ha.items():
            for kb, nb in hb.items():
                trinary[(ka > kb)-(ka < kb)] += na*nb
        chances = [Fraction(trinary[s], sum(trinary.values())) for s in (-1,0,1)]
        assert tuple(chances) == rank_chances(a, b, m)
        writer.writerow((m, sum(ha.values()), *map(rational, means), rational(means[0]-means[1]),
                         *map(rational, chances)))


def scale(writer):
    writer.writerow(("operation", "seconds", "verified_result"))
    a, b = (1050,1000,50), (1100,980,20)
    def direct(table, m):
        n = sum(table)
        denom = comb(n,m)
        return Fraction(len(table)*denom - sum(comb(n-c,m) for c in table), denom)
    start = perf_counter()
    legacy = [direct(a, m)-direct(b, m) for m in range(2101)]
    writer.writerow(("direct_binomial_2101_depths", f"{perf_counter()-start:.6f}", len(legacy)))
    start = perf_counter()
    fast = [ea-eb for ea, eb in zip(curve(a, 2100), curve(b, 2100))]
    elapsed = perf_counter()-start
    assert legacy == fast
    writer.writerow(("recurrent_2101_depths", f"{elapsed:.6f}", len(fast)))
    start = perf_counter()
    e = expectation((10**9-1, 1), 500_000_000)
    assert e == Fraction(3,2)
    writer.writerow(("two_classes_billion_items_half_depth", f"{perf_counter()-start:.6f}", rational(e)))
    a, b = read_counts(ROOT/"data/r08.csv").values()
    for m in (36, 240):
        start = perf_counter()
        ps = rank_chances(a, b, m)
        assert sum(ps) == 1
        writer.writerow((f"exact_pair_r08_depth_{m}", f"{perf_counter()-start:.6f}", number(ps[0])))


if __name__ == "__main__":
    modes = {"odds": odds, "witness": witness, "scale": scale}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=modes)
    mode = parser.parse_args().mode
    modes[mode](csv.writer(sys.stdout, lineterminator="\n"))
