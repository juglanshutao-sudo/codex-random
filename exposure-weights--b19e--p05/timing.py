"""Decode scalar OGIP time coordinates without adding small offsets to a large MJD."""
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

D = Decimal
DAY = D(86400)
UNITS = {"s": D(1), "d": DAY, "ms": D(".001"), "us": D(".000001"),
         "ns": D(".000000001"), "ks": D(1000), "min": D(60), "h": D(3600)}
POSITIONS = {"LOCAL": "TOPOCENTER", "GEOCENTRIC": "GEOCENTER",
             "SOLARSYSTEM": "BARYCENTER", "HELIOCENTRIC": "HELIOCENTER"}


def number(value, label):
    try:
        result = D(str(value).strip().upper().replace("D", "E"))
    except (ValueError, InvalidOperation):
        raise ValueError(f"{label} must contain a scalar finite number.") from None
    if not result.is_finite():
        raise ValueError(f"{label} must contain a finite number.")
    return result


def factor(unit, label):
    if unit not in UNITS:
        raise ValueError(f"{label} uses unsupported time unit {unit!r}; use s, d, ms, us, ns, ks, min or h.")
    return UNITS[unit]


def header_number(header, key):
    # FITS numeric lexical precision can exceed a Python float round trip.
    raw = header.cards[key].image[10:].split("/", 1)[0].strip()
    return number(raw, key)


def reference_number(primary, header, name, split, fallback=None):
    for h in (header, primary):
        present = [k in h for k in split]
        if name in h and any(present):
            raise ValueError(f"Ambiguous {name}: both scalar and split values are declared.")
        if name in h:
            return header_number(h, name)
        if any(present):
            if not all(present):
                raise ValueError(f"Incomplete {name}: supply both {split[0]} and {split[1]}.")
            return sum(header_number(h, k) for k in split)
    if fallback is None:
        raise ValueError(f"Missing {name}; supply a known MJD reference epoch.")
    return fallback


@dataclass(frozen=True)
class Clock:
    epoch: Decimal
    zero_s: Decimal
    unit: str
    scale: str
    position: str
    mission: str
    corrected: bool | None

    @classmethod
    def read(cls, primary, header):
        def value(k):
            return header.get(k, primary.get(k))
        scale = str(value("TIMESYS") or "").upper()
        if scale not in {"TT", "TAI", "TDB", "TCB", "TCG", "GPS"}:
            raise ValueError(f"Unsupported TIMESYS {scale!r}; use a common continuous time scale and MJDREF. Convert UTC with a leap-second-aware tool.")
        # A local reference declaration overrides an inherited position.
        source = header if "TIMEREF" in header or "TREFPOS" in header else primary
        named = [str(source[k]).upper() for k in ("TREFPOS", "TIMEREF") if k in source]
        positions = {POSITIONS.get(n, n) for n in named}
        if len(positions) != 1 or not positions <= {"TOPOCENTER", "GEOCENTER", "BARYCENTER", "HELIOCENTER"}:
            raise ValueError(f"Missing, unsupported or contradictory TREFPOS/TIMEREF: {named}.")
        unit = str(value("TIMEUNIT") or "")
        zero = reference_number(primary, header, "TIMEZERO", ("TIMEZERI", "TIMEZERF"), D(0))
        epoch = reference_number(primary, header, "MJDREF", ("MJDREFI", "MJDREFF"))
        if value("TIMEOFFS") not in (None, 0):
            raise ValueError("TIMEOFFS requires a timing transformation. Convert to explicit TIMEZERO before inspection.")
        corrected = value("CLOCKAPP")
        if corrected is not None and not isinstance(corrected, bool):
            raise ValueError("CLOCKAPP must be a FITS logical value.")
        return cls(epoch, zero * factor(unit, "TIMEUNIT"), unit, scale, positions.pop(),
                   str(value("TELESCOP") or "").upper(), corrected)

    def origin(self, reference):
        return (self.epoch - reference) * DAY + self.zero_s

    def describe(self):
        return {"mjdref": str(self.epoch), "timezero_s": str(self.zero_s),
                "timeunit": self.unit, "timesys": self.scale, "reference_position": self.position,
                "telescope": self.mission or None, "clockapp": self.corrected}


def compatible(a, b):
    for attr, key in (("scale", "TIMESYS"), ("position", "reference position"),
                      ("corrected", "CLOCKAPP")):
        if getattr(a, attr) != getattr(b, attr):
            raise ValueError(f"{key} mismatch between bins and GTI. Reconcile the input clocks before combining.")
    if a.position == "TOPOCENTER" and a.mission != b.mission:
        raise ValueError("Local telescope clocks differ. Transform the inputs to a common reference position.")
    warnings = []
    if a.corrected is None:
        warnings.append("CLOCKAPP is unspecified on both inputs; confirm both use the same clock corrections.")
    if a.position == "TOPOCENTER" and not a.mission:
        warnings.append("Both local clocks lack TELESCOP. Independently confirm the observing location.")
    return warnings


class Columns:
    def __init__(self, hdu, clock):
        self.hdu = hdu
        self.clock = clock
        self.indices = {name.upper(): i for i, name in enumerate(hdu.columns.names)}
        if len(self.indices) != len(hdu.columns):
            raise ValueError("Column names are ambiguous after case normalization.")

    def values(self, name, *, time=False, nullable=False):
        if name not in self.indices:
            raise ValueError(f"Missing column {name}.")
        i = self.indices[name]
        column = self.hdu.columns[i]
        field = self.hdu.data.field(i)
        if field.ndim != 1 or field.dtype.kind not in "iuf":
            raise ValueError(f"{name} must be a scalar numeric field.")
        if time:
            for key in ("TCTYP", "TCUNI", "TCRVL", "TCRPX", "TCDLT", "TRPOS"):
                if f"{key}{i+1}" in self.hdu.header:
                    raise ValueError(f"{key}{i+1} overrides the time coordinate for {name}; first convert to scalar elapsed time.")
        scale = factor(column.unit or self.clock.unit, name) if time else D(1)
        null = None
        if column.null is not None:
            null = (number(column.null, name) * number(column.bscale if column.bscale is not None else 1, name)
                    + number(column.bzero if column.bzero is not None else 0, name))
        for row, value in enumerate(field, 1):
            label = f"{name} row {row}"
            if nullable and str(value).lower() == "nan":
                yield None
                continue
            v = number(value.item(), label)
            if v == null:
                if not nullable:
                    raise ValueError(f"{label} is null.")
                yield None
            else:
                yield v * scale
