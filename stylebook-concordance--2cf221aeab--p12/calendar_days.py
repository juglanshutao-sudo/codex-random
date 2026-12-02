"""Integer civil-day transforms, with January-numbered years."""
from dataclasses import dataclass


@dataclass(frozen=True, order=True)
class Date:
    year: int
    month: int
    day: int

    def __str__(self):
        return f"{self.year:04d}-{self.month:02d}-{self.day:02d}"


LAST_JULIAN = Date(1752, 9, 2)
FIRST_GREGORIAN = Date(1752, 9, 14)


def calendar(date, profile):
    if profile != "england":
        if profile not in ("julian", "gregorian"):
            raise ValueError(f"Unknown calendar {profile!r}")
        return profile
    if date <= LAST_JULIAN:
        return "julian"
    if date >= FIRST_GREGORIAN:
        return "gregorian"
    raise ValueError(f"{date} falls in the English civil reform gap")


def day_number(date, system):
    year, month, day = date.year, date.month, date.day
    if system not in {"julian", "gregorian"}:
        raise ValueError("Select Julian or Gregorian arithmetic")
    leap = year % 4 == 0 and (system == "julian" or year % 100 != 0 or year % 400 == 0)
    lengths = (31, 28 + leap, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
    if not (1 <= month <= 12 and 1 <= day <= lengths[month - 1]):
        raise ValueError(f"{date} is not a {system} date")
    shift = (14 - month) // 12
    y = year + 4800 - shift
    m = month + 12 * shift - 3
    z = day + (153 * m + 2) // 5 + 365 * y + y // 4
    if system == "gregorian":
        return z - y // 100 + y // 400 - 32045
    return z - 32083


def from_day(z, system):
    if system == "england":
        system = "julian" if z <= day_number(LAST_JULIAN, "julian") else "gregorian"
    if system == "gregorian":
        a = z + 32044
        b = (4 * a + 3) // 146097
        c = a - (146097 * b) // 4
        century = 100 * b
    elif system == "julian":
        c, century = z + 32082, 0
    else:
        raise ValueError(f"Unknown calendar {system!r}")
    d = (4 * c + 3) // 1461
    e = c - (1461 * d) // 4
    m = (5 * e + 2) // 153
    return Date(century + d - 4800 + m // 10, m + 3 - 12 * (m // 10),
                e - (153 * m + 2) // 5 + 1)
