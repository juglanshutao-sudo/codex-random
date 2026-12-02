"""Causal, exclusive, two-tier page residency model. Python standard library."""
from collections import Counter
from dataclasses import dataclass


@dataclass(frozen=True)
class Epoch:
    index: int
    fast: int
    slow: int
    residents: tuple
    promoted: tuple
    demoted: tuple
    reversals: int

    @property
    def copies(self):
        return len(self.promoted) + len(self.demoted)


def replay(trace, capacity, policy, margin=6):
    if capacity < 1 or margin < 0 or policy not in {"instant", "hysteresis", "frozen"}:
        raise ValueError("capacity must be positive; margin nonnegative; policy instant/hysteresis/frozen")
    residents, previous, last_move = set(), Counter(), {}
    gap = margin if policy == "hysteresis" else 0
    for index, requests in enumerate(trace):
        if not requests:
            raise ValueError("each epoch must contain at least one read")
        promoted, demoted = [], []
        if policy != "frozen" or index == 1:
            outsiders = sorted(previous.keys() - residents, key=lambda p: (-previous[p], p))
            victims = sorted(residents, key=lambda p: (previous[p], p))
            vacancies = capacity - len(residents)
            promoted.extend(outsiders[:vacancies])
            for candidate, victim in zip(outsiders[vacancies:], victims):
                if previous[candidate] - previous[victim] <= gap:
                    break
                promoted.append(candidate)
                demoted.append(victim)
        residents.difference_update(demoted)
        residents.update(promoted)
        reversals = 0
        for direction, pages in (("up", promoted), ("down", demoted)):
            for page in pages:
                if page in last_move:
                    stamp, old_direction = last_move[page]
                    reversals += direction != old_direction and index - stamp <= 2
                last_move[page] = index, direction
        counts = Counter(requests)
        hits = sum(counts[p] for p in residents)
        yield Epoch(index, hits, len(requests) - hits, tuple(sorted(residents)),
                    tuple(promoted), tuple(demoted), reversals)
        previous = counts


def summarize(rows):
    totals = dict(fast=0, slow=0, copies=0, reversals=0)
    for row in rows:
        for key in totals:
            totals[key] += getattr(row, key)
    return totals
