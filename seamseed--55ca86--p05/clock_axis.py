"""UTC labels and an elapsed SI-nanosecond axis, including published leap seconds."""
from bisect import bisect_left, bisect_right
from datetime import date, timedelta

NS = 10**9
DAY = 86400
EPOCH = date(1970, 1, 1)
# UTC dates at the start of the day *after* each positive leap (IERS Bulletin C).
EFFECTIVE = """1972-07-01 1973-01-01 1974-01-01 1975-01-01 1976-01-01
1977-01-01 1978-01-01 1979-01-01 1980-01-01 1981-07-01 1982-07-01
1983-07-01 1985-07-01 1988-01-01 1990-01-01 1991-01-01 1992-07-01
1993-07-01 1994-07-01 1996-01-01 1997-07-01 1999-01-01 2006-01-01
2009-01-01 2012-07-01 2015-07-01 2017-01-01""".split()
BOUNDARIES = [(date.fromisoformat(s) - EPOCH).days * DAY for s in EFFECTIVE]
LEAP_AXIS = [p + i for i, p in enumerate(BOUNDARIES)]


def utc_start(year, doy, hour, minute, second, nanos):
    if not (0 <= hour < 24 and 0 <= minute < 60 and 0 <= second <= 60 and 0 <= nanos < NS):
        raise ValueError('invalid UTC time fields')
    day = date(year, 1, 1) + timedelta(days=doy - 1)
    if day.year != year:
        raise ValueError('invalid UTC day of year')
    wall = (day - EPOCH).days * DAY + hour * 3600 + minute * 60 + second
    if second == 60:
        if hour != 23 or minute != 59 or wall not in BOUNDARIES:
            raise ValueError('unlisted UTC leap second')
        leaps = bisect_left(BOUNDARIES, wall)
    else:
        leaps = bisect_right(BOUNDARIES, wall)
    return (wall + leaps) * NS + nanos


def utc_label(axis):
    seconds, nanos = divmod(round(axis), NS)
    leaps = bisect_left(LEAP_AXIS, seconds)
    at_leap = leaps < len(LEAP_AXIS) and LEAP_AXIS[leaps] == seconds
    days, second_of_day = divmod(seconds - leaps - int(at_leap), DAY)
    day = EPOCH + timedelta(days=days)
    hour, remain = divmod(second_of_day, 3600)
    minute, second = divmod(remain, 60)
    return f'{day.isoformat()}T{hour:02}:{minute:02}:{60 if at_leap else second:02}.{nanos:09}Z'
