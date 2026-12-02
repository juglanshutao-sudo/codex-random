"""Enumerate co-optimal setup-blind proposals, then repair each with directed lags."""
from bisect import bisect_right

from schedule import end_key, indexed, value


def optimal_proposals(jobs):
    """Return a lazy exclude-first traversal and the exact number of optimal paths."""
    ordered = sorted(jobs, key=end_key)
    ends = [j.end for j in ordered]
    gains, counts, edges = [0], [1], []
    for i, job in enumerate(ordered):
        previous = bisect_right(ends, job.start, 0, i)
        take = gains[previous] + job.value
        gain = max(take, gains[i])
        incl, excl = take == gain, gains[i] == gain
        edges.append((previous, incl, excl))
        gains.append(gain)
        counts.append(incl * counts[previous] + excl * counts[i])

    def walk():
        stack = [(len(ordered), None)]
        while stack:
            position, suffix = stack.pop()
            if not position:
                path = []
                while suffix is not None:
                    job, suffix = suffix
                    path.append(job)
                yield path
                continue
            i = position - 1
            previous, incl, excl = edges[i]
            if incl:
                stack.append((previous, (ordered[i], suffix)))
            if excl:
                stack.append((i, suffix))

    return walk(), counts[-1]


def audit(jobs, setup, limit):
    if limit < 1:
        raise ValueError("proposal limit must be positive")
    proposals, count = optimal_proposals(jobs)
    low = high = None
    checked = 0
    for proposal in proposals:
        repaired = indexed(proposal, setup)
        gain = value(repaired)
        if low is None or gain < low['value'] or gain > high['value']:
            witness = dict(value=gain, proposal=[j.id for j in proposal], repaired=[j.id for j in repaired])
            if low is None or gain < low['value']:
                low = witness
            if high is None or gain > high['value']:
                high = witness
        checked += 1
        if checked == limit:
            break
    return dict(optimal_proposals=count, evaluated=checked, exhaustive=checked == count,
                observed_min=low, observed_max=high)
