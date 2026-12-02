"""Touchstone legacy two-port S data, common positive real reference resistance."""
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
import cmath
import hashlib
import io
import math

import numpy as np

UNITS = {"HZ": 0, "KHZ": 3, "MHZ": 6, "GHZ": 9}


@dataclass
class Sweep:
    hz: list
    s: list
    z0: float
    sha256: str


def options(text):
    unit, fmt, z0 = "GHZ", "MA", 50.
    seen = set()
    words = iter(text.upper().split())
    for word in words:
        if word in UNITS:
            key, unit = "unit", word
        elif word in ("RI", "DB", "MA"):
            key, fmt = "format", word
        elif word == "S":
            key = "parameter"
        elif word == "R":
            key = "reference"
            z0 = float(next(words, "nan"))
            if not math.isfinite(z0) or z0 <= 0:
                raise ValueError("R requires one positive finite reference resistance")
        else:
            raise ValueError(f"unsupported option {word!r} (expected two-port S, common real R)")
        if key in seen:
            raise ValueError(f"repeated {key} declaration")
        seen.add(key)
    return unit, fmt, z0


def decode(a, b, fmt):
    x, y = float(a), float(b)
    if not math.isfinite(x) or not math.isfinite(y):
        raise ValueError("non-finite S value")
    if fmt == "RI":
        return complex(x, y)
    if fmt == "MA" and x < 0:
        raise ValueError("negative linear magnitude")
    mag = x if fmt == "MA" else 10**(x/20)
    return cmath.rect(mag, math.radians(y))


def read(path):
    path = Path(path)
    if path.suffix.lower() != ".s2p":
        raise ValueError(f"{path}: expected .s2p")
    hz, matrices = [], []
    opt = None
    # Only complete legacy two-port records are accepted on a single line.
    content = path.read_bytes()
    with io.TextIOWrapper(io.BytesIO(content),encoding="utf-8-sig") as stream:
        for line, raw in enumerate(stream, 1):
            text = raw.partition("!")[0].strip()
            if not text:
                continue
            try:
                if text.startswith("["):
                    raise ValueError("Touchstone keyword/2.x file unsupported")
                if text.startswith("#"):
                    if opt is not None:
                        raise ValueError("duplicate option line")
                    opt = options(text[1:])
                    continue
                if opt is None:
                    raise ValueError("expected # option line before data")
                unit, fmt, _ = opt
                fields = text.split()
                if len(fields) != 9:
                    raise ValueError(f"expected 9 columns, found {len(fields)} (noise blocks and wrapped rows unsupported)")
                val = Decimal(fields[0])
                if not val.is_finite() or not math.isfinite(float(val)) or val < 0:
                    raise ValueError("invalid frequency")
                parts = val.as_tuple()
                f = Decimal((parts.sign, parts.digits, parts.exponent + UNITS[unit]))
                if not math.isfinite(float(f)):
                    raise ValueError("frequency overflows Hz")
                if hz and f <= hz[-1]:
                    raise ValueError(f"frequency {f} Hz must exceed {hz[-1]} Hz")
                s11, s21, s12, s22 = (decode(*fields[i:i+2], fmt) for i in range(1,9,2))
                hz.append(f)
                matrices.append(np.array([[s11, s12], [s21, s22]]))
            except (ValueError, OverflowError, InvalidOperation) as exc:
                raise ValueError(f"{path}:{line}: {exc}") from exc
    if not hz:
        raise ValueError(f"{path}: no two-port records")
    return Sweep(hz, matrices, opt[2], hashlib.sha256(content).hexdigest())


def write(path, hz, matrices, z0):
    with Path(path).open("w", encoding="ascii", newline="\n") as out:
        out.write(f"! DUT ports run VNA1 to VNA2. Columns: S11 S21 S12 S22\n# Hz S RI R {z0:.17g}\n")
        for f, s in zip(hz, matrices):
            terms = [s[0,0], s[1,0], s[0,1], s[1,1]]
            data = " ".join(f"{z.real:.17g} {z.imag:.17g}" for z in terms)
            out.write(f"{f} {data}\n")
