"""RFC 5545 duration arithmetic for alarm schedules."""
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
import re


class AuditError(ValueError):
    """Input cannot be interpreted reliably."""


@dataclass(frozen=True)
class Duration:
    days: int
    seconds: int
    clock_part: bool

    def apply(self, anchor: datetime) -> datetime:
        # Nominal days follow local dates. Hours/minutes/seconds follow elapsed time.
        local = anchor + timedelta(days=self.days) if self.days else anchor
        elapsed = local.astimezone(UTC) + timedelta(seconds=self.seconds)
        return elapsed.astimezone(anchor.tzinfo)

    @property
    def positive(self):
        return self.days > 0 or self.seconds > 0


_SPAN = re.compile(
    r"(?P<sign>[+-]?)P(?:(?P<week>[0-9]+)W|(?:(?P<day>[0-9]+)D)?"
    r"(?:T(?:(?P<hour>[0-9]+)H)?(?:(?P<minute>[0-9]+)M)?"
    r"(?:(?P<second>[0-9]+)S)?)?)", re.I
)


def duration(raw):
    match = _SPAN.fullmatch(raw)
    if not match or raw.upper().endswith(("P", "T")):
        raise AuditError(f"invalid duration {raw!r}")
    parts = {k: int(match[k] or 0) for k in ("week", "day", "hour", "minute", "second")}
    sign = -1 if match["sign"] == "-" else 1
    days = parts["day"] + 7 * parts["week"]
    secs = parts["hour"] * 3600 + parts["minute"] * 60 + parts["second"]
    return Duration(sign * days, sign * secs, "T" in raw.upper())


def repeat_times(first, interval, count):
    yield first
    current = first
    for _ in range(count):
        current = interval.apply(current)
        yield current


def stamp(dt):
    return dt.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")
