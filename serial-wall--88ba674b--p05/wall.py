"""Inclusive-day KBART calendar-bucket walls. Ordinals may lie outside the window."""
from datetime import date
import re


def bucket_start(today: date, count: int, unit: str) -> int:
    """Start of the most recent count buckets, including the bucket containing today."""
    if unit == "D":
        return max(1, today.toordinal() - count + 1)
    if unit == "Y":
        return date(max(1, today.year - count + 1), 1, 1).toordinal()
    month = max(0, (today.year - 1) * 12 + today.month - count)
    return date(month // 12 + 1, month % 12 + 1, 1).toordinal()


def wall_bounds(rule: str, today: date) -> tuple[int, int]:
    lo, hi = 1, today.toordinal()
    types = set()
    for token in rule.strip().split(";") if rule.strip() else []:
        match = re.fullmatch(r"([RP])([1-9][0-9]{0,8})([DMY])", token.strip().upper())
        if not match or match[1] in types:
            raise ValueError(f"unsupported or repeated embargo rule {rule!r}")
        kind, digits, unit = match.groups()
        types.add(kind)
        start = bucket_start(today, int(digits), unit)
        if kind == "R":
            lo = start
        else:
            hi = start - 1
    return lo, hi
