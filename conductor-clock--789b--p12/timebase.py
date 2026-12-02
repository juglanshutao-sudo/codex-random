"""Exact SMPTE addresses for a single 24-hour reel."""
from dataclasses import dataclass
from fractions import Fraction
import re


class ClockError(ValueError):
    pass


@dataclass(frozen=True)
class Rate:
    fps: Fraction
    nominal: int
    drop: int = 0

    @property
    def day(self):
        return self.nominal * 86400 - self.drop * (1440 - 144)

    def frame(self, address):
        separator = ";" if self.drop else ":"
        pattern = rf"([0-9]{{2}}):([0-9]{{2}}):([0-9]{{2}}){separator}([0-9]{{2}})"
        match = re.fullmatch(pattern, address)
        if not match:
            raise ClockError(f"expected HH:MM:SS{separator}FF, got {address!r}")
        hh, mm, ss, ff = map(int, match.groups())
        if hh >= 24 or mm >= 60 or ss >= 60 or ff >= self.nominal:
            raise ClockError(f"address out of range: {address!r}")
        if mm % 10 and ss == 0 and ff < self.drop:
            raise ClockError(f"nonexistent drop-frame label {address!r}")
        minutes = hh * 60 + mm
        skipped = self.drop * (minutes - minutes // 10)
        return (minutes * 60 + ss) * self.nominal + ff - skipped

    def address(self, frame):
        if not 0 <= frame < self.day:
            raise ClockError("frame outside single 24-hour reel")
        if self.drop:
            # First minute of a ten-minute block is full length.
            full = 60 * self.nominal
            short = full - self.drop
            block, within = divmod(frame, full + 9 * short)
            if within < full:
                minute, slot = 0, within
            else:
                minute, slot = divmod(within - full, short)
                minute += 1
                slot += self.drop
            minutes = block * 10 + minute
        else:
            minutes, slot = divmod(frame, 60 * self.nominal)
        hh, mm = divmod(minutes, 60)
        ss, ff = divmod(slot, self.nominal)
        separator = ";" if self.drop else ":"
        return f"{hh:02}:{mm:02}:{ss:02}{separator}{ff:02}"


RATES = {
    "23.976": Rate(Fraction(24000, 1001), 24),
    "24": Rate(Fraction(24), 24),
    "25": Rate(Fraction(25), 25),
    "29.97ndf": Rate(Fraction(30000, 1001), 30),
    "29.97df": Rate(Fraction(30000, 1001), 30, 2),
    "30": Rate(Fraction(30), 30),
    "50": Rate(Fraction(50), 50),
    "59.94df": Rate(Fraction(60000, 1001), 60, 4),
    "59.94ndf": Rate(Fraction(60000, 1001), 60),
    "60": Rate(Fraction(60), 60),
}
