"""Sensitivity to the prevalence of stale timetable information. All ratios are exact."""
import argparse
import csv
from fractions import Fraction as F
import sys

from headway import cohorts, distribution, mean, quantile, timetable


def changes(tables, lead):
    old, new, period = tables
    answer = []
    for model in ['uniform', 'old-info', 'updated-info']:
        groups = cohorts(model, old, new, period, lead, 0)
        before, after, harmed = distribution(groups, old, new, period)
        answer.append((before, after, harmed))
    return answer


def break_even(outcomes, informed):
    """Old-informed fraction of ALL passengers at fixed updated-informed share."""
    shifts = [mean(after) - mean(before) for before, after, _ in outcomes]
    uniform, stale, updated = shifts
    intercept = uniform * (1 - informed) + updated * informed
    slope = stale - uniform
    if slope == 0:
        return 'all' if intercept == 0 else 'none'
    root = -intercept / slope
    return str(root) if 0 <= root <= 1-informed else 'none'


def summarize(outcomes, stale, informed):
    weights = [1 - stale - informed, stale, informed]
    if min(weights) < 0:
        raise ValueError('shares must be nonnegative and sum to at most one')
    before, after = [], []
    harmed = F(0)
    for weight, (original, edited, worse) in zip(weights, outcomes):
        if weight:
            before.extend((lo, hi, mass * weight) for lo, hi, mass in original)
            after.extend((lo, hi, mass * weight) for lo, hi, mass in edited)
            harmed += worse * weight
    return dict(uniform=weights[0], stale=stale, updated=informed,
                delta_mean=mean(after) - mean(before), share_worse=harmed,
                before_p95=quantile(before), after_p95=quantile(after),
                break_even_stale_share=break_even(outcomes, informed))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--gaps', default='2,8,2,8')
    parser.add_argument('--strength', default='1')
    parser.add_argument('--budget', default='3')
    parser.add_argument('--lead', default='1')
    parser.add_argument('--updated', default='0', help='fraction of all passengers using the new timetable')
    parser.add_argument('--stale', default='3/8', help='fraction of all passengers still using the old timetable')
    parser.add_argument('--scan', type=int, metavar='N', help='split [0,1-updated] into N intervals and include the exact break-even point')
    args = parser.parse_args()
    try:
        tables = timetable([F(v) for v in args.gaps.split(',')], F(args.strength), F(args.budget))
        updated = F(args.updated)
        if not 0 <= updated <= 1:
            raise ValueError('updated must be in [0,1]')
        data = changes(tables, F(args.lead))
        if args.scan is None:
            shares = [F(args.stale)]
        else:
            if args.scan <= 0:
                raise ValueError('scan must be a positive integer')
            shares = {F(i, args.scan) * (1-updated) for i in range(args.scan + 1)}
            crossing = break_even(data, updated)
            if crossing not in ('none','all'):
                shares.add(F(crossing))
        writer = None
        for stale in sorted(shares):
            row = dict(gaps=args.gaps, strength=F(args.strength), budget=F(args.budget), lead=F(args.lead),
                       **summarize(data, stale, updated))
            if writer is None:
                writer = csv.DictWriter(sys.stdout, row.keys(), lineterminator='\n')
                writer.writeheader()
            writer.writerow(row)
    except (ValueError, ZeroDivisionError) as error:
        parser.error(str(error))


if __name__ == '__main__':
    main()
