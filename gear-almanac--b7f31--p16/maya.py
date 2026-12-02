"""Yucatec Calendar Round phases relative to 4 Ajaw 3 K’ank’in."""
from datetime import date
import re

from cycles import Rule, combine


EPOCH = date(2012, 12, 21)
DAY_NAMES = (
    "Imix’", "Ik’", "Ak’b’al", "K’an", "Chikchan", "Kimi", "Manik’", "Lamat",
    "Muluk", "Ok", "Chuwen", "Eb’", "B’en", "Ix", "Men", "K’ib’", "Kab’an",
    "Etz’nab’", "Kawak", "Ajaw",
)
MONTHS = (
    "Pop", "Wo’", "Sip", "Sotz’", "Sek", "Xul", "Yaxk’in", "Mol", "Ch’en",
    "Yax", "Sak’", "Keh", "Mak", "K’ank’in", "Muwan", "Pax", "K’ayab",
    "Kumk’u", "Wayeb",
)


def name_key(name):
    return name.casefold().translate(str.maketrans("", "", "’ʼ'"))


def parse_label(value, names):
    match = re.fullmatch(r"([0-9]{1,2}) +([^\s]+)", value.strip())
    if not match or not value.isprintable():
        raise ValueError(f"历名格式须为数字、空格及名称，例如 4 {names[0]}")
    number, name = match.groups()
    key = name_key(name)
    for index, item in enumerate(names):
        if name_key(item) == key:
            return int(number), index
    raise ValueError(f"未知历名 {name!r}，可选名称见 --help")


def named_rules(tzolkin, haab):
    number, day_index = parse_label(tzolkin, DAY_NAMES)
    if not 1 <= number <= 13:
        raise ValueError("Tzolk’in 数字范围为 1 至 13")
    month_day, month = parse_label(haab, MONTHS)
    last_day = 4 if month == len(MONTHS) - 1 else 19
    if month_day > last_day:
        raise ValueError(f"{MONTHS[month]} 月的日期范围为 0 至 {last_day}")
    # Both wheels advance one position per day from the documented anchor.
    sacred = combine((Rule("number", number - 4, 13),
                      Rule("day", day_index - DAY_NAMES.index("Ajaw"), 20)))
    haab_anchor = 20 * MONTHS.index("K’ank’in") + 3
    civil_phase = (20 * month + month_day - haab_anchor) % 365
    return [Rule("Tzolk’in", sacred.phase, 260, tzolkin),
            Rule("Haab", civil_phase, 365, haab)]
