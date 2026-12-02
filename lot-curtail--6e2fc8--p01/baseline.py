"""V0: fixed-plan OC and reject-only average inspection using tail sums."""
import csv
import sys
from fractions import Fraction
from math import comb


def accepted(lot, defects, draws, cutoff):
    low = max(0, draws - (lot - defects))
    high = min(cutoff, draws, defects)
    return Fraction(sum(comb(defects, k) * comb(lot - defects, draws - k)
                        for k in range(low, high + 1)), comb(lot, draws))


def replacement_oc(lot, defects, draws, cutoff):
    return Fraction(sum(comb(draws, k) * defects**k * (lot - defects)**(draws-k)
                        for k in range(cutoff + 1)), lot**draws)


def main():
    csvout = csv.writer(sys.stdout, lineterminator="\n")
    csvout.writerow(["lot", "defects", "n", "c", "fixed_pa", "replacement_pa",
                     "reject_only_asn", "reject_only_mean_saved"])
    lot, n, c = 40, 15, 2
    for defects in range(lot + 1):
        asn = sum(accepted(lot, defects, t, c) for t in range(n))
        csvout.writerow([lot, defects, n, c, accepted(lot, defects, n, c),
                         replacement_oc(lot, defects, n, c), asn, n - asn])


if __name__ == "__main__":
    main()
