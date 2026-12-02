"""Capacity-capped convex workload relaxation for chronological prefixes."""
from collections import defaultdict
from heapq import heapify, heappop, heappush


def suffix_bound(rows, counts, changes):
    """Return (lower bound, None) or (None, local conflict details).

    Each row is (seat, day, eligible names, published name or None).
    """
    days = defaultdict(list)
    capacity_days = defaultdict(set)
    keepable = set()
    published = 0
    size = 0
    for seat, day, eligible, original in rows:
        size += 1
        days[day].append((seat, eligible))
        if original is not None:
            published += 1
            if original in eligible:
                keepable.add((day, original))
        if not eligible:
            return None, dict(slot=seat, kind='empty_domain')
        for name in eligible:
            capacity_days[name].add(day)
    for day_rows in days.values():
        union = set().union(*(eligible for _, eligible in day_rows))
        if len(union) < len(day_rows):
            return None, dict(slot=day_rows[0][0], kind='daily_capacity',
                              seats=[seat for seat, _ in day_rows], candidates=sorted(union))

    heap = [(2*counts[n]+1, n, len(days_available)) for n, days_available in capacity_days.items()]
    heapify(heap)
    total = sum(k*k for k in counts.values())
    for _ in range(size):
        marginal, name, left = heappop(heap)
        total += marginal
        if left > 1:
            heappush(heap, (marginal+2, name, left-1))
    return (changes+published-len(keepable), total), None


def evaluate(slots, workers, history, times, base, changes, reject):
    """Evaluate the actual production prefix bound and capture one witness."""
    def rows():
        for s in slots:
            sid = s['id']
            eligible = {e['id'] for e in workers if reject(e, s) is None}
            yield sid, times[sid][0].date(), eligible, base.get(sid)
    bound, conflict = suffix_bound(rows(), {n: len(h) for n,h in history.items()}, changes)
    if conflict and conflict['kind'] == 'empty_domain':
        seat = next(s for s in slots if s['id']==conflict['slot'])
        conflict['exclusions'] = {e['id']: reject(e,seat) for e in workers}
    return bound, conflict
