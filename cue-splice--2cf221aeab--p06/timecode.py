"""Frame-exact, single-day SMPTE counting conventions."""
import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Clock:
    nominal: int
    drop: int = 0

    @property
    def day(self):
        return (self.nominal * 600 - self.drop * 9) * 144

    def parse(self, label):
        match = re.fullmatch(r"([0-9]{2}):([0-9]{2}):([0-9]{2})([:;])([0-9]{2})", label)
        if not match:
            raise ValueError(f"invalid timecode {label!r}")
        h, m, s, sep, f = match.groups()
        h, m, s, f = map(int, (h, m, s, f))
        if h >= 24 or m >= 60 or s >= 60 or f >= self.nominal:
            raise ValueError(f"timecode component out of range: {label}")
        if sep != (";" if self.drop else ":"):
            raise ValueError(f"separator disagrees with clock: {label}")
        if m % 10 and s == 0 and f < self.drop:
            raise ValueError(f"skipped drop-frame label: {label}")
        minutes = h * 60 + m
        return ((minutes * 60 + s) * self.nominal + f
                - self.drop * (minutes - minutes // 10))

    def format(self, frame):
        if not (0 <= frame < self.day):
            raise ValueError(f"frame outside single-day timeline: {frame}")
        n, d = self.nominal, self.drop
        blocks, rem = divmod(frame, 600 * n - 9 * d)
        skipped_minutes = max(0, (rem - d) // (60 * n - d))
        label_frame = frame + d * (blocks * 9 + skipped_minutes)
        seconds, f = divmod(label_frame, n)
        minutes, s = divmod(seconds, 60)
        h, m = divmod(minutes, 60)
        sep = ";" if d else ":"
        return f"{h:02}:{m:02}:{s:02}{sep}{f:02}"


CLOCKS = {
    **{str(n): Clock(n) for n in (24, 25, 30, 50, 60)},
    "29.97df": Clock(30, 2), "59.94df": Clock(60, 4)
}
