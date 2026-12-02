"""Civil time and occurrence arithmetic for a single GTFS service day."""

from dataclasses import dataclass
from functools import lru_cache
from datetime import datetime, time, timedelta, timezone


def service_on(day, rules, exceptions):
    active = {
        key: 'weekly' for key, (first, last, weekdays) in rules.items()
        if first <= day <= last and weekdays[day.weekday()]
    }
    for key, kind in exceptions.get(day, {}).items():
        active[key] = 'added' if kind == 1 else 'removed'
    return active


def service_anchor(service_day, zone):
    noon = datetime.combine(service_day, time(12), zone)
    return noon.astimezone(timezone.utc) - timedelta(hours=12)


@lru_cache(maxsize=4)
def civil_utc_intervals(day, zone):
    """All UTC intervals displaying this civil date, including unusual midnights."""
    following = day + timedelta(days=1)
    boundaries = [datetime.combine(d,time(),zone) for d in (day,following)]
    if all(t.utcoffset() == t.replace(fold=1).utcoffset() for t in boundaries):
        start,end = (t.astimezone(timezone.utc) for t in boundaries)
        return ((start,end),)
    # When midnight repeats or does not exist, fold=0..fold=1 alone can
    # misclassify times. E.g. St John's rolled 00:01 back to the previous day.
    # All UTC offsets have magnitude <24h. A scan is exact at GTFS resolution
    # and only needed for these exceptional boundary dates, once per report.
    current = datetime.combine(day,time(),timezone.utc) - timedelta(days=1)
    stop = datetime.combine(following,time(),timezone.utc) + timedelta(days=1)
    tick = timedelta(seconds=1)
    active_since = None
    intervals = []
    while current < stop:
        active = current.astimezone(zone).date() == day
        if active and active_since is None:
            active_since = current
        elif not active and active_since is not None:
            intervals.append((active_since,current))
            active_since = None
        current += tick
    return tuple(intervals)


def civil_ranges(service_day, civil_day, zone):
    anchor = service_anchor(service_day,zone)
    return tuple((int((start-anchor).total_seconds()),int((end-anchor).total_seconds()))
                 for start,end in civil_utc_intervals(civil_day,zone))


def partition_count(window, ranges):
    """Inside and outside the selected disjoint cuts of this particular window."""
    inside = []
    outside = []
    cursor = window.start
    for low,high in ranges:
        start,end = max(low,window.start), min(high,window.end)
        if start >= end:
            continue
        if cursor < start:
            outside.append((cursor,start))
        inside.append((start,end))
        cursor = end
    if cursor < window.end:
        outside.append((cursor,window.end))
    return window.count_union(inside),window.count_union(outside)


@dataclass(frozen=True)
class Window:
    start: int
    end: int
    headway: int
    kind: str

    def count(self, lower=None, upper=None):
        start = self.start if lower is None else max(self.start, lower)
        end = self.end if upper is None else min(self.end, upper)
        width = max(0, end - start)
        if self.kind == 'headway':
            # One arbitrary integer phase in [0, headway), separate per row.
            return width // self.headway, (width + self.headway - 1) // self.headway
        first_index = (start - self.start + self.headway - 1) // self.headway
        after_index = (end - self.start + self.headway - 1) // self.headway
        exact = max(0, after_index - first_index)
        return exact, exact

    def count_union(self, cuts):
        """Shared phase bounds across disjoint cuts already clipped to this row."""
        if not cuts:
            return 0,0
        if len(cuts) == 1:
            return self.count(*cuts[0])
        if self.kind != 'headway':
            total = sum(self.count(start,end)[0] for start,end in cuts)
            return total,total

        # Whole headways contribute for every phase. The remainder contributes
        # for a contiguous subset of residues modulo the headway. Sweep changes
        # in that residue set once, preserving the same phase across every cut.
        period = self.headway
        changes = {0:0, period:0}
        base = 0
        for start,end in cuts:
            whole,extra = divmod(end-start,period)
            base += whole
            if not extra:
                continue
            begin = (start-self.start) % period
            finish = begin+extra
            changes[begin] = changes.get(begin,0)+1
            if finish > period:
                changes[0] += 1
                finish -= period
            changes[finish] = changes.get(finish,0)-1
        current = base
        totals = []
        for position,change in sorted(changes.items()):
            if position < period:
                current += change
                totals.append(current)
        return min(totals),max(totals)
