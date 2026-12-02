"""Exact, periodic passenger waiting-time experiments. No third-party packages."""
import argparse
import bisect
import csv
from fractions import Fraction as F
from itertools import accumulate, product
import sys


def timetable(gaps, strength, budget):
    if not gaps or any(h <= 0 for h in gaps):
        raise ValueError("headways must be positive")
    if not 0 <= strength <= 1 or budget < 0:
        raise ValueError("strength must be in [0,1] and budget must be nonnegative")
    period = sum(gaps)
    old = list(accumulate([F(0), *gaps[:-1]]))
    shift = [F(i * period, len(old)) - time for i, time in enumerate(old)]
    peak = max(map(abs, shift))
    alpha = min(strength, budget / peak) if peak else F(0)
    new = [time + alpha * move for time, move in zip(old, shift)]
    return old, new, period


def wait(time, departures, period):
    phase = time % period
    index = bisect.bisect_left(departures, phase)
    return (departures[index] if index < len(departures) else period) - phase


def cohorts(model, old, new, period, lead, pulse):
    """(start before, start after, duration, probability). Zero duration is an atom."""
    if model == 'uniform':
        return [(0, 0, period, F(1))]
    if model == 'pulse':
        return [(pulse, pulse, 0, F(1))]
    if lead < 0 or lead > period:
        raise ValueError("arrival lead must be between zero and one cycle")
    targets = old if model == 'old-info' else new
    return [(a - lead, b - lead, lead, F(1, len(old))) for a,b in zip(old, targets)]


def cuts(start, length, departures, period):
    """Phase of each departure relative to the cohort origin (span <= one cycle)."""
    for departure in departures:
        delta = (departure - start) % period
        if 0 < delta < length:
            yield delta


def distribution(groups, old, new, period):
    before, after, increased = [], [], F(0)
    for a, b, length, weight in groups:
        if length == 0:
            u, v = wait(a, old, period), wait(b, new, period)
            before.append((u, u, weight))
            after.append((v, v, weight))
            increased += weight * (v > u)
            continue
        bounds = sorted({0, length, *cuts(a, length, old, period),
                         *cuts(b, length, new, period)})
        for left, right in zip(bounds, bounds[1:]):
            half = F(right - left, 2)
            u = wait(a + left + half, old, period)
            v = wait(b + left + half, new, period)
            w = weight * (right - left) / length
            before.append((u-half, u+half, w))
            after.append((v-half, v+half, w))
            increased += w * (v > u)
    return before, after, increased


def mean(parts):
    return sum(F(lo + hi, 2) * mass for lo,hi,mass in parts)


def quantile(parts, probability=F(95,100)):
    """Invert the exact CDF of a weighted mixture of atoms and uniform intervals."""
    events = {}
    for lo, hi, weight in parts:
        start = events.setdefault(lo, [F(0),F(0)])
        if lo == hi:
            start[0] += weight
        else:
            density = weight / (hi - lo)
            start[1] += density
            events.setdefault(hi, [F(0),F(0)])[1] -= density
    previous, cdf, density = min(events), F(0), F(0)
    for x,(atom, change) in sorted(events.items()):
        end = cdf + density * (x-previous)
        if density and end >= probability:
            return previous + (probability-cdf)/density
        cdf = end + atom
        if cdf >= probability:
            return x
        previous, density = x, density + change
    raise ArithmeticError("invalid probability mass")


def analyze(gaps, strength, budget, model, lead, pulse):
    old, new, period = timetable(gaps,strength,budget)
    groups = cohorts(model,old,new,period,lead,pulse)
    u,v,harmed = distribution(groups,old,new,period)
    base, edited = mean(u), mean(v)
    return dict(headways=','.join(map(str,gaps)), strength=strength, budget=budget,
                model=model, lead=lead, pulse_phase=pulse, period=period, buses=len(old),
                original=' '.join(map(str,old)), shaped=' '.join(map(str,new)),
                max_move=max(abs(a-b) for a,b in zip(old,new)),
                before_mean=base, after_mean=edited, delta_mean=edited-base,
                before_p95=quantile(u), after_p95=quantile(v), share_worse=harmed)


MODELS = ['uniform','old-info','updated-info','pulse']
SCHEDULES = [[5,5,5,5],[2,8,2,8],[1,2,3,14]]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sweep', action='store_true', help='emit the registered factorial experiment as CSV')
    parser.add_argument('--gaps', default='2,8,2,8', help='positive cyclic headways in minutes, comma separated')
    parser.add_argument('--strength', default='1')
    parser.add_argument('--budget', default='3', help='maximum departure displacement in minutes')
    parser.add_argument('--model', choices=MODELS, default='uniform')
    parser.add_argument('--lead', default='1', help='window before each target bus, in minutes')
    parser.add_argument('--pulse', default='7/4', help='time of a point arrival, modulo cycle')
    args = parser.parse_args()
    try:
        if args.sweep:
            configs = product(SCHEDULES,[F(0),F(1,2),F(1)],[F(0),F(1),F(3),F(10)],MODELS)
        else:
            configs = [([F(x) for x in args.gaps.split(',')],F(args.strength),F(args.budget),args.model)]
        writer = None
        for gaps, strength, budget, model in configs:
            row = analyze(gaps,strength,budget,model,F(args.lead),F(args.pulse))
            if writer is None:
                writer = csv.DictWriter(sys.stdout, row.keys(), lineterminator='\n')
                writer.writeheader()
            writer.writerow(row)
    except (ValueError, ZeroDivisionError) as error:
        parser.error(str(error))


if __name__ == '__main__':
    main()
