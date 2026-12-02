"""Weighted monotone response estimation in CIELAB lightness units."""
import bisect
from collections import Counter, defaultdict
import math
from statistics import fmean


def measured_number(value, label):
    if isinstance(value, bool):
        raise ValueError(f'{label} must be a number')
    try:
        number = float(value)
    except OverflowError:
        raise ValueError(f'{label} must be finite and between 0 and 100') from None
    except (TypeError, ValueError):
        raise ValueError(f'{label} must be a number') from None
    if not math.isfinite(number) or not 0 <= number <= 100:
        raise ValueError(f'{label} must be finite and between 0 and 100')
    return number


def check_rows(records):
    result, seen = [], set()
    for index, row in enumerate(records, 2):
        group, patch = row['group'], row['patch']
        if not isinstance(group, str) or not isinstance(patch, str) or not group.strip() or not patch.strip():
            raise ValueError(f'row {index}: group and patch IDs are required')
        key = (group.strip(), patch.strip())
        if key in seen:
            raise ValueError(f'row {index}: duplicate group/patch {key!r}')
        seen.add(key)
        result.append(dict(group=key[0], patch=key[1], k=measured_number(row['k'], 'K'),
                           lstar=measured_number(row['lstar'], 'L*')))
    if not result:
        raise ValueError('empty observations')
    return sorted(result, key=lambda r: (r['group'], r['k'], r['patch']))


def project(rows):
    """Each sheet has total weight one. Merge tied K before PAVA."""
    counts = Counter(row['group'] for row in rows)
    at = defaultdict(lambda: [0., 0.])
    for row in rows:
        w = 1 / counts[row['group']]
        at[row['k']][0] += w * row['lstar']
        at[row['k']][1] += w
    xs = sorted(at)
    if len(xs) < 2:
        raise ValueError('training requires at least two distinct K settings in each fold')
    blocks = []
    for i, x in enumerate(xs):
        total, weight = at[x]
        blocks.append((i, i+1, total, weight))
        while len(blocks) >= 2:
            a, b = blocks[-2:]
            if a[2]/a[3] >= b[2]/b[3]:
                break
            blocks[-2:] = [(a[0], b[1], a[2]+b[2], a[3]+b[3])]
    return [(xs[i], min(100., max(0., total / weight)))
            for start, stop, total, weight in blocks for i in range(start, stop)]


def predict(curve, k):
    if not curve[0][0] <= k <= curve[-1][0]:
        raise ValueError(f'K {k:g} outside measured support [{curve[0][0]:g}, {curve[-1][0]:g}]')
    i = bisect.bisect_left([p[0] for p in curve], k)
    if curve[i][0] == k:
        return curve[i][1]
    a, b = curve[i-1], curve[i]
    return a[1] + (k-a[0]) / (b[0]-a[0]) * (b[1]-a[1])


def compress(points, limit):
    """Add the knot with largest absolute vertical approximation error."""
    if not limit or limit >= len(points):
        return points
    kept = {0, len(points)-1}
    while len(kept) < limit:
        curve = [points[i] for i in sorted(kept)]
        error, _, idx = max((abs(y - predict(curve,x)), -i, i)
                            for i,(x,y) in enumerate(points) if i not in kept)
        if error < 1e-10:
            break
        kept.add(idx)
    return [points[i] for i in sorted(kept)]


def inverse(curve, target):
    if target > curve[0][1] or target < curve[-1][1]:
        return dict(status='unreachable', k_low=None, k_high=None, k_mid=None)
    hits = [x for x,y in curve if y == target]
    if hits:
        low, high = min(hits), max(hits)
    else:
        for (xa,ya),(xb,yb) in zip(curve, curve[1:]):
            if ya > target > yb:
                low = high = xa + ((target-ya)/(yb-ya))*(xb-xa)
                break
    return dict(status='plateau' if high > low else 'unique', k_low=low,
                k_high=high, k_mid=(low+high)/2)


def scores(curve, rows):
    errors = [abs(predict(curve,r['k'])-r['lstar']) for r in rows]
    return dict(patches=len(errors), mae=fmean(errors), max_abs=max(errors))


def groups(rows):
    return sorted({r['group'] for r in rows})


def fit(rows):
    labels = groups(rows)
    if len(labels) < 2:
        raise ValueError('training requires at least two independent groups')
    candidates = [2, 3, 5, 9, 0]
    folds = []
    for label in labels:
        train = [r for r in rows if r['group'] != label]
        test = [r for r in rows if r['group'] == label]
        base = project(train)
        for limit in candidates:
            curve = compress(base, limit)
            try:
                metric = scores(curve, test)
            except ValueError as error:
                raise ValueError(f'validation group {label}: {error}') from None
            folds.append(dict(held_out=label, limit=limit, knots=len(curve), **metric))
    averages = {limit:fmean(f['mae'] for f in folds if f['limit'] == limit) for limit in candidates}
    selected = min(candidates, key=averages.get)
    base = project(rows)
    return dict(format='tint-apprentice-v1', groups=labels, selected_limit=selected,
                curve=compress(base,selected), baseline=compress(base,2), observations=rows,
                cv=dict(metric='equal-group mean absolute L* error', mean_mae=averages, folds=folds))
