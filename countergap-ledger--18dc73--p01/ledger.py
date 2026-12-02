"""Countergap Ledger: apportion cumulative counter changes on a UTC hour grid."""
import argparse
import csv
import os
import re
import sys
import tempfile
from collections import Counter
from datetime import datetime, timedelta, timezone
from fractions import Fraction
from pathlib import Path

HOUR = timedelta(hours=1)
FIELDS = ['start_utc', 'end_utc', 'anchor_start_utc', 'anchor_end_utc', 'gap_hours',
          'gap_ticks', 'estimate_ticks', 'lower_ticks', 'upper_ticks', 'basis']


def stamp(t):
    return t.isoformat(timespec='minutes').replace('+00:00', 'Z')


def read_anchors(path):
    with Path(path).open(newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != ['time', 'reading_ticks']:
            raise ValueError(f'{path}: expected CSV header time,reading_ticks')
        anchors = []
        for line, row in enumerate(reader, 2):
            try:
                if any(digits[6:].strip('0') for digits in re.findall(r'[.,](\d+)', row['time'])):
                    raise ValueError('timestamp precision exceeds the supported microsecond grid')
                timestamp = row['time']
                t = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                if t.tzinfo is None:
                    raise ValueError('include timezone offset')
                # CPython folds a fractional offset with zero whole seconds to UTC.
                fraction = re.search(r'([+-])00(?::?00(?::?00)?)?[.,](\d+)$', timestamp)
                if fraction:
                    micros = int(fraction[2][:6].ljust(6, '0'))
                    sign = 1 if fraction[1] == '+' else -1
                    t = t.replace(tzinfo=timezone(sign * timedelta(microseconds=micros)))
                t = t.astimezone(timezone.utc)
                if t.minute or t.second or t.microsecond:
                    raise ValueError('timestamp is off the UTC hour grid')
                val = int(row['reading_ticks'])
                if None in row or val < 0:
                    raise ValueError('expected a nonnegative integer reading')
                if anchors and (t <= anchors[-1][0] or val < anchors[-1][1]):
                    raise ValueError('time must increase and counter must never decrease')
                anchors.append((t, val))
            except (ArithmeticError, TypeError, AttributeError, ValueError) as exc:
                raise ValueError(f'{path}:{line}: {exc}') from exc
    if len(anchors) < 2:
        raise ValueError(f'{path}: at least two readings required')
    return anchors


def fit(anchors):
    sums, counts = Counter(), Counter()
    for (t, a), (u, b) in zip(anchors, anchors[1:]):
        if u - t == HOUR:
            sums[t.hour] += b - a
            counts[t.hour] += 1
    return {h: (counts[h], Fraction(sums[h], counts[h])) for h in counts}


def shares(total, weights, cap):
    """Continuous proportional split with saturation, then largest remainders."""
    values = [0] * len(weights)
    remaining = total
    active = list(range(len(weights)))
    while remaining:
        weight_sum = sum(weights[i] for i in active)
        quotas = ([Fraction(remaining * weights[i], weight_sum) for i in active]
                  if weight_sum else [Fraction(remaining, len(active))] * len(active))
        saturated = {i for i, q in zip(active, quotas) if q >= cap}
        if saturated:
            for i in saturated:
                values[i] = cap
            remaining -= cap * len(saturated)
            active = [i for i in active if i not in saturated]
            continue
        residuals = []
        for i, q in zip(active, quotas):
            values[i] = int(q)
            residuals.append((q - values[i], -i))
        left = remaining - sum(values[i] for i in active)
        for _, neg_i in sorted(residuals, reverse=True)[:left]:
            values[-neg_i] += 1
        break
    return values


def reconstruct(anchors, training=(), method='phase', cap=None, min_samples=3):
    if training and training[-1][0] > anchors[0][0]:
        raise ValueError('training extends past first target anchor')
    if training:
        last_time, last_reading = training[-1]
        first_time, first_reading = anchors[0]
        if first_reading < last_reading or (first_time == last_time and first_reading != last_reading):
            raise ValueError('inconsistent cumulative readings between training and target')
    if min_samples < 1 or (cap is not None and cap < 0):
        raise ValueError('min-samples must be positive and max-per-hour nonnegative')
    profile = fit(training)
    for (start, a), (end, b) in zip(anchors, anchors[1:]):
        width = (end - start) // HOUR
        total = b - a
        limit = total if cap is None else cap
        if total > width * limit:
            raise ValueError(f'{stamp(start)} to {stamp(end)}: {total} exceeds capacity {width * limit}')
        lower, upper = max(0, total - (width - 1) * limit), min(total, limit)
        phases = [(start.hour + i) % 24 for i in range(width)]
        weights = [1] * width
        basis = 'uniform'
        if width == 1:
            basis = 'measured'
        elif lower == upper:
            basis = 'bound_determined'
        elif method == 'phase':
            if all(profile.get(h, (0, 0))[0] >= min_samples for h in phases):
                weights = [profile[h][1] for h in phases]
                basis = 'phase' if any(weights) else 'uniform_zero_history'
            else:
                basis = 'uniform_sparse_history'
        allocations = shares(total, weights, limit)
        for i, value in enumerate(allocations):
            t = start + i * HOUR
            yield dict(zip(FIELDS, (stamp(t), stamp(t + HOUR), stamp(start), stamp(end),
                                    width, total, value, lower, upper, basis)))


def write_rows(rows, out):
    writer = csv.DictWriter(out, fieldnames=FIELDS, lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('anchors', type=Path, help='CSV with time,reading_ticks')
    parser.add_argument('--training', type=Path, help='earlier cumulative readings')
    parser.add_argument('--method', choices=['phase', 'uniform'], default='phase')
    parser.add_argument('--max-per-hour', type=int, metavar='TICKS')
    parser.add_argument('--min-samples', type=int, default=3)
    parser.add_argument('--output', type=Path, help='CSV destination (default: stdout)')
    args = parser.parse_args(argv)
    try:
        inputs = {p.resolve() for p in [args.anchors, args.training] if p}
        if args.output and args.output.resolve() in inputs:
            raise ValueError('output must differ from input files')
        anchors = read_anchors(args.anchors)
        train = read_anchors(args.training) if args.training else []
        rows = reconstruct(anchors, train, args.method, args.max_per_hour, args.min_samples)
        # Spooling protects an existing report and stdout from late invalid gaps.
        with tempfile.TemporaryFile(mode='w+', encoding='utf-8', newline='') as staged:
            write_rows(rows, staged)
            staged.seek(0)
            if args.output:
                tmp = None
                try:
                    with tempfile.NamedTemporaryFile(mode='w', dir=args.output.parent,
                                                     delete=False, encoding='utf-8', newline='') as f:
                        tmp = f.name
                        import shutil
                        shutil.copyfileobj(staged, f)
                    os.replace(tmp, args.output)
                finally:
                    if tmp:
                        Path(tmp).unlink(missing_ok=True)
            else:
                import shutil
                shutil.copyfileobj(staged, sys.stdout)
    except (ValueError, OSError, csv.Error) as exc:
        parser.exit(2, f'ledger: {exc}\n')


if __name__ == '__main__':
    main()
