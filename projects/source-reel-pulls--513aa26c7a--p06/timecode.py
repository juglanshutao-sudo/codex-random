"""CMX label conversion. Physical frame positions never use floating point."""
import re

RATES = {"24": 24, "25": 25, "30": 30, "29.97df": 30}
LABEL = re.compile(r"([0-9]{2}):([0-9]{2}):([0-9]{2})([:;])([0-9]{2})")


def parse(label, rate):
    match = LABEL.fullmatch(label)
    if not match:
        raise ValueError(f"invalid timecode {label!r}")
    h, m, s, sep, f = match.groups()
    h, m, s, f = map(int, (h, m, s, f))
    base = RATES[rate]
    drop = rate == "29.97df"
    if h >= 24 or m >= 60 or s >= 60 or f >= base or (sep == ";" and not drop):
        raise ValueError(f"timecode out of range or separator conflicts with rate: {label}")
    minutes = 60 * h + m
    if drop and m % 10 and s == 0 and f < 2:
        raise ValueError(f"nonexistent drop-frame label: {label}")
    nominal = ((minutes * 60 + s) * base) + f
    return nominal - (2 * (minutes - minutes // 10) if drop else 0)


def format_tc(frame, rate):
    base = RATES[rate]
    sep = ":"
    if rate == "29.97df":
        # Each 10-minute block has 17982 real frames. Its first minute has
        # 1800, and each subsequent minute skips the labels ;00 and ;01.
        blocks, tail = divmod(frame, 17982)
        frame += 18 * blocks + 2 * max(0, (tail - 2) // 1798)
        sep = ";"
    seconds, f = divmod(frame, base)
    minutes, s = divmod(seconds, 60)
    h, m = divmod(minutes, 60)
    return f"{h:02}:{m:02}:{s:02}{sep}{f:02}"
