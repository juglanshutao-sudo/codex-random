"""Unit insertions, strict threshold, equal resident-key budgets."""
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction


@dataclass(frozen=True)
class Bounds:
    low: int
    high: int


class SpaceSaving:
    name = "SpaceSaving"

    def __init__(self, slots, tie_rule="lexical"):
        if slots < 1:
            raise ValueError("slots must be positive")
        if tie_rule not in ("lexical", "oldest"):
            raise ValueError("unknown tie rule")
        self.tie_rule = tie_rule
        self.slots = slots
        self.values = {}  # key -> (estimate, inherited error)
        self.evictions = 0

    def add(self, key):
        if key in self.values:
            count, error = self.values[key]
            self.values[key] = count + 1, error
            return
        minimum = 0
        victim = None
        if len(self.values) == self.slots:
            if self.tie_rule == "lexical":
                victim = min(self.values, key=lambda k: (self.values[k][0], k))
            else:
                # dict iteration keeps residence order; updates do not move a key.
                victim = min(self.values, key=lambda k: self.values[k][0])
            minimum, _ = self.values.pop(victim)
            self.evictions += 1
        self.values[key] = minimum + 1, minimum
        return victim

    def absent_ceiling(self):
        if len(self.values) < self.slots:
            return 0
        return min(count for count, _ in self.values.values())

    def bounds(self, key):
        if key in self.values:
            count, error = self.values[key]
            return Bounds(count - error, count)
        return Bounds(0, self.absent_ceiling())


class MisraGries:
    name = "Misra-Gries"

    def __init__(self, slots):
        if slots < 1:
            raise ValueError("slots must be positive")
        self.slots = slots
        self.values = {}
        self.decrements = 0

    def add(self, key):
        if key in self.values or len(self.values) < self.slots:
            self.values[key] = self.values.get(key, 0) + 1
            return
        self.decrements += 1
        for resident in list(self.values):
            self.values[resident] -= 1
            if not self.values[resident]:
                del self.values[resident]

    def absent_ceiling(self):
        return self.decrements

    def bounds(self, key):
        count = self.values.get(key, 0)
        return Bounds(count, count + self.decrements)


def summarize(events, slots):
    exact = Counter()
    sketches = (SpaceSaving(slots), MisraGries(slots))
    for key in events:
        exact[key] += 1
        for sketch in sketches:
            sketch.add(key)
    return exact, sketches


def assess(exact, sketch, threshold):
    """Only resident IDs may be emitted. Endpoints are integer count bounds."""
    truth = {key for key, count in exact.items() if count > threshold}
    keys = {}
    errors = []
    for key, count in sorted(exact.items()):
        resident = key in sketch.values
        interval = sketch.bounds(key)
        if not interval.low <= count <= interval.high:
            raise AssertionError((key, count, interval))
        # Doubled midpoint error avoids floating-point accumulation.
        errors.append(abs(interval.low + interval.high - 2 * count))
        keys[key] = dict(actual=count, resident=resident, low=interval.low,
                         high=interval.high)
    reports = {}
    for policy, field in (("possible", "high"), ("certified", "low")):
        emitted = {key for key, row in keys.items()
                   if row["resident"] and row[field] > threshold}
        reports[policy] = dict(tp=sorted(emitted & truth), fp=sorted(emitted - truth),
                               fn=sorted(truth - emitted))
    return dict(keys=keys, reports=reports, absent_ceiling=sketch.absent_ceiling(),
                midpoint_mae=str(Fraction(sum(errors), 2 * len(errors) or 1)),
                max_midpoint_error=max(errors, default=0) / 2)


def scores(report):
    tp, fp, fn = (len(report[key]) for key in ("tp", "fp", "fn"))
    return dict(tp=tp, fp=fp, fn=fn,
                precision=tp / (tp + fp) if tp + fp else None,
                recall=tp / (tp + fn) if tp + fn else None)
