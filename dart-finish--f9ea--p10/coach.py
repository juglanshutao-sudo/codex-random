"""Finite-visit Bellman recursion. All 62 legal aims compete in every state."""
from functools import lru_cache
from board import AIMS, HITS


class Coach:
    def __init__(self, model):
        self.model = model
        unique = sorted(set(HITS.values()))
        self.outcomes = unique
        self.rows = []
        for aim in AIMS:
            row = model.rows[aim]
            total = sum(weight for _, weight in row)
            masses = {}
            for hit, weight in row:
                key = unique.index(HITS[hit])
                masses[key] = masses.get(key, 0) + weight
            self.rows.append(tuple((i, w / total) for i, w in masses.items()))
        self.best = lru_cache(maxsize=None)(self._best)

    def _values(self, start, left, darts, visits):
        # All bust branches spend this visit, including a first-dart bust.
        bust = self.best(start, start, 3, visits - 1) if visits > 1 else 0.
        values = {}
        for points, _ in self.outcomes:
            remain = left - points
            if remain >= 2 and remain not in values:
                if darts > 1:
                    values[remain] = self.best(start, remain, darts - 1, visits)
                else:
                    values[remain] = self.best(remain, remain, 3, visits - 1) if visits > 1 else 0.
        payoff = [1. if points == left and double else values.get(left - points, bust)
                  for points, double in self.outcomes]
        return [sum(payoff[i] * mass for i, mass in row) for row in self.rows]

    def _best(self, start, left, darts, visits):
        if visits == 0 or left > 60 * (darts + 3 * (visits - 1) - 1) + 50:
            return 0.
        return max(self._values(start, left, darts, visits))

    def rank(self, s):
        values = self._values(s.start, s.left, s.darts, s.visits)
        # Deadline ties can include deliberate busts. Prefer checkout on this dart,
        # then checkout this visit, then the lower immediate chance of busting.
        short = self._values(s.start, s.left, s.darts, 1) if s.visits > 1 else values
        keys = []
        for i, row in enumerate(self.rows):
            win_now = bust_now = 0.
            for index, mass in row:
                points, double = self.outcomes[index]
                remaining = s.left - points
                if remaining == 0 and double:
                    win_now += mass
                elif remaining < 2:
                    bust_now += mass
            keys.append(tuple(round(v, 13) for v in
                              (-values[i], -win_now, -short[i], bust_now)))
        order = sorted(range(len(AIMS)), key=keys.__getitem__)
        return [(AIMS[i], values[i]) for i in order]


@lru_cache(maxsize=None)
def route(left, darts):
    """Shortest perfect-accuracy checkout, then prefer high trebles, familiar doubles."""
    if darts == 0:
        return ()
    for aim in AIMS:
        if HITS[aim] == (left, True):
            return (aim,)
    if darts > 1:
        candidates = []
        for aim in AIMS:
            remain = left - HITS[aim][0]
            if 2 <= remain <= 60 * (darts - 2) + 50:
                tail = route(remain, darts - 1)
                if tail:
                    candidates.append((aim,) + tail)
        if candidates:
            return min(candidates, key=len)
    return ()


def chart_aim(s):
    """Play a shortest exact route. If none fits this visit, take the largest safe score."""
    ideal = route(s.left, s.darts)
    if ideal:
        return ideal[0]
    return max((a for a in AIMS if s.left - HITS[a][0] >= 2), key=lambda a: HITS[a][0])


def chart_chance(model, initial):
    """Evaluate the entire chart policy on the same throw model as the adaptive policy."""
    from board import settle, status

    @lru_cache(maxsize=None)
    def visit(s):
        result = status(s)
        if result != "PLAYING":
            return float(result == "WON")
        row = model.rows[chart_aim(s)]
        total = sum(weight for _, weight in row)
        return sum(w * visit(settle(s, hit)[0]) for hit, w in row) / total

    return visit(initial)


def readout(model, aim, state):
    from board import settle
    now = bust = 0
    row = model.rows[aim]
    for hit, n in row:
        _, outcome = settle(state, hit)
        if outcome == "CHECKOUT":
            now += n
        elif outcome.startswith("BUST"):
            bust += n
    total = sum(n for _, n in row)
    return now / total, bust / total
