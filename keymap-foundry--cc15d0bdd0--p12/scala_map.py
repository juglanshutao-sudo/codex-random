"""Scala scale and keyboard-map reader. All intervals are stored in cents."""
from dataclasses import dataclass
import math
import re


def numbered(path):
    raw = path.read_bytes()
    try:
        source = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        source = raw.decode("latin-1")
    return [(i, s.strip()) for i, s in enumerate(source.splitlines(), 1)
            if not s.lstrip().startswith("!")]


def read_number(path, row, convert):
    line, text = row
    try:
        return convert(text.split()[0])
    except (ValueError, IndexError, OverflowError, ZeroDivisionError) as err:
        raise ValueError(f"{path}:{line}: invalid value {text!r} ({err})") from err


def pitch(token):
    if "." in token:
        cents = float(token)
    else:
        if not re.fullmatch(r"[0-9]+(?:/[0-9]+)?", token):
            raise ValueError("expected cents with a decimal point or an integer ratio")
        num, _, den = token.partition("/")
        cents = 1200 * (math.log2(int(num)) - math.log2(int(den or "1")))
    if not math.isfinite(cents):
        raise ValueError("nonfinite interval")
    return cents


@dataclass(frozen=True)
class Scale:
    name: str
    notes: tuple

    def cents(self, degree):
        cycle, pos = divmod(degree, len(self.notes))
        return cycle * self.notes[-1] + (self.notes[pos-1] if pos else 0.0)


def read_scale(path):
    rows = numbered(path)
    if not rows:
        raise ValueError(f"{path}: missing scale description")
    _, name = rows.pop(0)  # Scala permits an empty description.
    rows = [row for row in rows if row[1]]
    if not rows:
        raise ValueError(f"{path}: missing scale size")
    size = read_number(path, rows.pop(0), int)
    if size < 1 or size != len(rows):
        raise ValueError(f"{path}: need a repeating scale; declared {size}, found {len(rows)} pitches")
    return Scale(name, tuple(read_number(path, row, pitch) for row in rows))


@dataclass(frozen=True)
class Keyboard:
    first: int
    last: int
    middle: int
    reference: int
    hz: float
    stride: int
    slots: tuple

    def location(self, key, scale):
        size = len(self.slots) or len(scale.notes)
        cycle, slot = divmod(key-self.middle, size)
        degree = self.slots[slot] if self.slots else slot
        stride = self.stride if self.slots and self.stride else len(scale.notes)
        if degree is None:
            return cycle, slot, None, None
        mapped_degree = cycle * stride + degree
        return cycle, slot, mapped_degree, scale.cents(mapped_degree)

    def validate(self):
        if not (0 <= self.first <= self.last <= 127 and 0 <= self.middle <= 127
                and 0 <= self.reference <= 127):
            raise ValueError("KBM MIDI keys must be 0..127 with first <= last")
        if not math.isfinite(self.hz) or self.hz <= 0 or self.stride < 0:
            raise ValueError("KBM requires positive finite reference Hz and nonnegative formal octave")


def read_keyboard(path):
    rows = [row for row in numbered(path) if row[1]]
    if len(rows) < 7:
        raise ValueError(f"{path}: expected seven KBM header fields")
    size, first, last, middle, ref = [read_number(path, x, int) for x in rows[:5]]
    hz = read_number(path, rows[5], float)
    stride = read_number(path, rows[6], int)
    if size > 16384:
        raise ValueError(f"{path}: map exceeds 16384 supported slots")
    if size < 0 or len(rows) > 7+size:
        raise ValueError(f"{path}: expected {size} mapping entries, got {len(rows)-7}")
    slots = tuple(None if row[1].split()[0].lower() == "x" else read_number(path, row, int)
                  for row in rows[7:])
    return Keyboard(first, last, middle, ref, hz, stride, slots + (None,) * (size-len(slots)))
