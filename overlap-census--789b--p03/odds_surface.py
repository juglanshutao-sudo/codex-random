"""Exact conditional inclusion odds and estimator risk on a two-visit preference grid."""
import csv
import sys
from fractions import Fraction as F

from census import Design, rows_and_summary

ODDS = (F(1, 27), F(1, 9), F(1, 3), F(2, 3), F(1), F(3, 2), F(3), F(9), F(27))


def rates(odds):
    return odds / (1 + odds), F(1, 2)


def surface():
    for first in ODDS:
        for second in ODDS:
            _, result = rows_and_summary(Design(24, 12, 8, 8, rates(first), rates(second)))
            a, b = result["inclusion1A"], result["inclusion1B"]
            marginal_odds = a * (1 - b) / (b * (1 - a))
            yield dict(first_odds=first, second_odds=second,
                       conditional_first_odds=marginal_odds,
                       coverage=result["coverage95"], chapman_bias=result["chap_bias_all"],
                       zero_overlap=result["p_zero"])


if __name__ == "__main__":
    rows = list(surface())
    by_pair = {(r["first_odds"], r["second_odds"]): r for r in rows}
    for (first, second), row in by_pair.items():
        for metric in ("coverage", "chapman_bias", "zero_overlap"):
            # Exchanging visits or relabeling the two equal-sized groups preserves R.
            assert row[metric] == by_pair[second, first][metric]
            assert row[metric] == by_pair[1 / first, 1 / second][metric]
    writer = csv.DictWriter(sys.stdout, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
