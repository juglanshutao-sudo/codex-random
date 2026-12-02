"""Calendar day ordinals with day 0 = 0001-01-01; no leap seconds."""
import calendar
from datetime import date
from fractions import Fraction as F
import re

ALIASES = {"360_day": "360_day", "365_day": "noleap", "noleap": "noleap",
           "366_day": "all_leap", "all_leap": "all_leap",
           "proleptic_gregorian": "proleptic_gregorian"}
SCALES = {"days": 1, "hours": 24, "minutes": 1440, "seconds": 86400}
MONTHS = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)


def canonical(name):
    if name not in ALIASES:
        raise ValueError(f"unsupported calendar {name!r}; choose from {', '.join(ALIASES)}")
    return ALIASES[name]


def months(cal, year):
    if cal == "360_day":
        return (30,) * 12
    leap = cal == "all_leap" or (cal == "proleptic_gregorian" and calendar.isleap(year))
    return MONTHS[:1] + (28 + int(leap),) + MONTHS[2:]


def first(cal, year):
    if not 1 <= year <= 9999:
        raise ValueError("calendar year must be in 1..9999")
    if cal == "proleptic_gregorian":
        return date(year, 1, 1).toordinal() - 1
    return (year - 1) * sum(months(cal, year))


def year_of(cal, day):
    integer = int(day // 1)
    if integer < 0 or integer > first(cal, 9999):
        raise ValueError("coordinate outside supported range 0001-01-01..9999-01-01")
    if day > first(cal, 9999):
        raise ValueError("coordinate after 9999-01-01")
    if cal == "proleptic_gregorian":
        return date.fromordinal(integer + 1).year
    return integer // sum(months(cal, 1)) + 1


def axis_units(units, cal):
    match = re.fullmatch(r"(days|hours|minutes|seconds) since (\d{4})-(\d{2})-(\d{2})(?:[ T](\d{2}):(\d{2})(?::(\d{2}(?:\.\d+)?))?)?(?: ?(?:Z|\+00:00))?", units)
    if not match:
        raise ValueError(f"unsupported time units {units!r}; expected e.g. 'days since 2000-01-01'")
    unit, y, m, d, h, minute, sec = match.groups()
    y, m, d, h, minute = map(int, (y, m, d, h or 0, minute or 0))
    sec = F(sec or 0)
    ml = months(cal, y)
    if not 1 <= m <= 12 or not 1 <= d <= ml[m-1] or h > 23 or minute > 59 or sec >= 60:
        raise ValueError(f"invalid epoch for {cal}: {units}")
    day = first(cal, y) + sum(ml[:m-1]) + d - 1
    return day + (h * 3600 + minute * 60 + sec) / 86400, SCALES[unit]


def segments(cal, bounds):
    """Split cells at January 1. Return fractions within each labeled year."""
    for index, (left, right) in enumerate(bounds):
        pos = left
        while pos < right:
            year = year_of(cal, pos)
            start, stop = first(cal, year), first(cal, year+1)
            end = min(right, stop)
            yield (year, F(pos-start, stop-start), F(end-start, stop-start), index)
            pos = end


def regular(cal, start, end, frequency):
    if not 1 <= start <= end <= 9998:
        raise ValueError("years must satisfy 1 <= first <= last <= 9998")
    bounds = []
    for year in range(start, end+1):
        pos = first(cal, year)
        for length in months(cal, year):
            if frequency == "daily":
                bounds.extend((day, day+1) for day in range(pos, pos+length))
            else:
                bounds.append((pos, pos+length))
            pos += length
    return bounds
