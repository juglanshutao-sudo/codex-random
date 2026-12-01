"""Civil time and occurrence arithmetic for a single GTFS service day."""

from dataclasses import dataclass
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


def civil_slice(service_day, civil_day, zone):
    """GTFS elapsed seconds whose timestamps fall on the requested local date."""
    origin = service_anchor(service_day, zone)
    following = civil_day + timedelta(days=1)
    midnights = (datetime.combine(d, time(), zone) for d in (civil_day, following))
    return tuple(int((m.astimezone(timezone.utc) - origin).total_seconds()) for m in midnights)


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
