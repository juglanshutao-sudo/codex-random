"""Exact power for one inclusive threshold on indivisible, named voting blocs."""
from fractions import Fraction
from math import factorial


def validate(members, quota):
    if not 1 <= len(members) <= 64:
        raise ValueError("supply 1 to 64 members")
    names = set()
    total = 0
    for name, weight in members:
        if not isinstance(name, str) or not name.strip() or not name.isprintable():
            raise ValueError("member names must be printable, nonblank strings")
        if name in names:
            raise ValueError(f"duplicate member name {name!r}")
        names.add(name)
        if type(weight) is not int or weight < 0:
            raise ValueError(f"weight for {name!r} must be a nonnegative integer")
        total += weight
    if type(quota) is not int or not 1 <= quota <= total:
        raise ValueError(f"quota must be an integer from 1 to total weight ({total})")
    return total


def predecessor_table(members, excluded, ceiling):
    """Map (size, weight) to multiplicity and one representative member mask."""
    states = {(0, 0): (1, 0)}
    for index, (_, weight) in enumerate(members):
        if index == excluded:
            continue
        updated = states.copy()
        for (size, votes), (count, mask) in states.items():
            if votes + weight > ceiling:
                continue
            key = (size + 1, votes + weight)
            if key in updated:
                known, representative = updated[key]
                updated[key] = (known + count, representative)
            else:
                updated[key] = (count, mask | (1 << index))
        if len(updated) > 100_000:
            raise ValueError("more than 100000 reachable size/weight pairs; reduce the assembly size or use a quota closer to either endpoint")
        states = updated
    return states


def analyze(members, quota):
    total = validate(members, quota)
    n = len(members)
    order_factors = [factorial(k) * factorial(n-1-k) for k in range(n)]
    dual_quota = total - quota + 1
    count_complements = dual_quota < quota
    threshold = min(quota, dual_quota)
    full_mask = (1 << n) - 1
    rows = []
    for i, (name, weight) in enumerate(members):
        histogram = [0] * n
        witness = None
        if weight:
            best = None
            states = predecessor_table(members, i, threshold - 1)
            for (size, votes), (count, mask) in states.items():
                if votes + weight < threshold:
                    continue
                if count_complements:
                    size = n - 1 - size
                    votes = total - weight - votes
                    mask = full_mask ^ (1 << i) ^ mask
                histogram[size] += count
                candidate = (size, votes, mask)
                if best is None or candidate < best:
                    best = candidate
            if best is not None:
                _, votes, mask = best
                before = [label for j, (label, _) in enumerate(members) if mask & (1 << j)]
                witness = dict(losing=before, winning=before + [name],
                               before_weight=votes, after_weight=votes+weight)
        swings = sum(histogram)
        pivots = sum(count * factor for count, factor in zip(histogram, order_factors))
        rows.append(dict(name=name, weight=weight, seat_share=str(Fraction(weight, total)),
                         swings=swings, swings_by_predecessor_count=histogram,
                         pivotal_orders=pivots, shapley_shubik=str(Fraction(pivots, factorial(n))),
                         absolute_banzhaf=str(Fraction(swings, 1 << (n-1))),
                         dummy=swings == 0, veto=total-weight < quota, witness=witness))
    all_swings = sum(r['swings'] for r in rows)
    for row in rows:
        row['banzhaf'] = str(Fraction(row['swings'], all_swings))
    return dict(quota=quota, total_weight=total, orderings=factorial(n),
                other_coalitions_per_member=1 << (n-1), total_swings=all_swings, members=rows)


def sweep_rows(members, first, last):
    """Count all requested thresholds in one traversal per nonzero member."""
    total = validate(members, first)
    if type(last) is not int or not first <= last <= total:
        raise ValueError(f'sweep requires 1 <= first <= last <= {total}')
    if last - first >= 1000:
        raise ValueError('request at most 1000 consecutive quotas using --first and --last')

    # Each q and its complementary threshold have the same swing and order counts.
    effective = [min(q, total + 1 - q) for q in range(first, last + 1)]
    low, high = min(effective), max(effective)
    span = high - low + 1
    n = len(members)
    order_factors = [factorial(k) * factorial(n-1-k) for k in range(n)]
    all_orders = factorial(n)
    all_subsets = 1 << (n-1)
    counts = []
    total_swings = [0] * span
    for i, (_, weight) in enumerate(members):
        swings = [0] * (span + 1)
        orders = [0] * (span + 1)
        if weight:
            states = predecessor_table(members, i, high - 1)
            for (size, votes), (count, _) in states.items():
                # A coalition of weight s swings at every quota in [s+1, s+w].
                start = max(low, votes + 1) - low
                stop = min(high, votes + weight) + 1 - low
                if start < stop:
                    swings[start] += count
                    swings[stop] -= count
                    pivot_count = count * order_factors[size]
                    orders[start] += pivot_count
                    orders[stop] -= pivot_count
        for j in range(span):
            if j:
                swings[j] += swings[j-1]
                orders[j] += orders[j-1]
            total_swings[j] += swings[j]
        counts.append((swings, orders))

    for q, threshold in enumerate(effective, first):
        j = threshold - low
        for (name, weight), (swings, orders) in zip(members, counts):
            yield (q, name, weight, swings[j], str(Fraction(swings[j], total_swings[j])),
                   str(Fraction(swings[j], all_subsets)), orders[j], str(Fraction(orders[j], all_orders)))
