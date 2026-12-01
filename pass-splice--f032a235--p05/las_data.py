"""Read numeric LAS 2.0 records with exact coordinates and physical line spans."""
from collections import Counter
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
import re

NUMBER = re.compile(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][+-]?\d+)?", re.ASCII)
HEADER = re.compile(r"([^\s.]+)\s*\.([^\s]*)\s*(.*)")
FOOT = Fraction("0.3048")
LENGTH = {"FT": FOOT, "F": FOOT, "M": Fraction(1), "IN": Fraction("0.0254"),
          "CM": Fraction("0.01"), "MM": Fraction("0.001")}


class InputError(ValueError):
    pass


def number(raw):
    if not isinstance(raw, str) or len(raw) > 128 or not NUMBER.fullmatch(raw):
        raise InputError(f"expected a finite decimal, got {raw!r}")
    d = Decimal(raw)
    if abs(d.as_tuple().exponent) > 300:
        raise InputError(f"unsupported decimal exponent: {raw}")
    return Fraction(d)


def display(value):
    """Emit an exact decimal if finite, otherwise a reduced ratio."""
    denominator = value.denominator
    powers = []
    for prime in (2, 5):
        count = 0
        while denominator % prime == 0:
            denominator //= prime
            count += 1
        powers.append(count)
    if denominator != 1:
        return str(value)
    places = max(powers)
    if not places:
        return str(value.numerator)
    digits = str(abs(value.numerator) * 2**(places-powers[0]) * 5**(places-powers[1])).zfill(places+1)
    return ("-" if value < 0 else "") + digits[:-places] + "." + digits[-places:]


def depth_scale(unit):
    if unit.upper() not in ("M", "FT", "F"):
        raise InputError(f"unsupported depth unit {unit!r}; use M or FT")
    return LENGTH[unit.upper()]


def factor(source, target):
    if not source or not target:
        raise InputError("blank channel unit; supply an audited unit in the LAS")
    if source == target:
        return Fraction(1)
    # Only enumerated spellings are aliases. Case encodes SI prefix magnitude.
    aliases = {"ft": "FT", "f": "F", "m": "M", "in": "IN", "cm": "CM", "mm": "MM",
               "api": "API", "gapi": "GAPI", "gAPI": "GAPI", "v/v": "V/V", "cfcf": "CFCF"}
    a, b = aliases.get(source, source), aliases.get(target, target)
    families = (LENGTH, {"V": 1, "mV": Fraction(1,1000)},
                {"mPa": Fraction(1,1000), "Pa": 1, "kPa": 1000, "MPa": 1000000},
                {"GAPI": 1, "API": 1}, {"V/V": 1, "CFCF": 1, "%": Fraction(1,100)})
    for family in families:
        if a in family and b in family:
            return Fraction(family[a]) / family[b]
    raise InputError(f"incompatible or unsupported units {source!r} -> {target!r}")


@dataclass(frozen=True)
class Curve:
    name: str
    unit: str
    occurrence: int
    description: str


@dataclass(frozen=True)
class Record:
    depth: Fraction
    raw: tuple
    values: tuple
    first: int
    last: int


@dataclass
class Log:
    path: object
    checksum: str
    header: dict
    curves: list
    null: Fraction
    records: list


def read_las(path):
    blob = path.read_bytes()
    try:
        lines = blob.decode("utf-8-sig").splitlines()
    except UnicodeDecodeError:
        lines = blob.decode("latin-1").splitlines()
    section = ""
    seen = set()
    header, counts, curves, data = {}, Counter(), [], []
    for ln, line in enumerate(lines, 1):
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        if s.startswith("~"):
            if section == "A":
                raise InputError(f"{path}:{ln}: unexpected section after data")
            section = s[1:2].upper()
            if section in seen and section in {"V", "W", "C", "A"}:
                raise InputError(f"{path}:{ln}: repeated ~{section}")
            seen.add(section)
            continue
        if section == "A":
            data.append((ln, s.split()))
        elif section in {"V", "W", "C", "P"}:
            body, _, desc = s.partition(":")
            match = HEADER.fullmatch(body.strip())
            if not match:
                raise InputError(f"{path}:{ln}: malformed header {s!r}")
            name, unit, value = match.groups()
            name = name.upper()
            if section == "C":
                counts[name] += 1
                curves.append(Curve(name, unit, counts[name], desc.strip()))
            elif section in {"V", "W"} or name == "LMF":
                key = section, name
                if key in header:
                    raise InputError(f"{path}:{ln}: duplicate ~{section} {name}")
                header[key] = (unit, value.strip())
    def field(section, name):
        if (section, name) not in header:
            raise InputError(f"{path}: missing ~{section} {name}")
        return header[section, name]
    if number(field("V","VERS")[1]) != 2:
        raise InputError(f"{path}: requires LAS 2.0")
    wrap = field("V","WRAP")[1].upper()
    if wrap not in ("YES", "NO") or len(curves) < 2 or not data:
        raise InputError(f"{path}: invalid WRAP or missing curves/data")
    if curves[0].name not in {"DEPT","DEPTH","INDEX"}:
        raise InputError(f"{path}: unsupported depth mnemonic {curves[0].name!r}")
    scale = depth_scale(curves[0].unit)
    limits = {}
    for name in ("STRT","STOP","STEP"):
        unit, value = field("W", name)
        if depth_scale(unit) != scale:
            raise InputError(f"{path}: {name} unit conflicts with index")
        limits[name] = number(value)
    null = number(field("W","NULL")[1])
    records, raw, first = [], [], 0
    for ln, tokens in data:
        if not raw:
            first = ln
            if wrap == "YES" and len(tokens) != 1:
                raise InputError(f"{path}:{ln}: wrapped depth must be alone")
        raw.extend(tokens)
        if wrap == "YES" and len(raw) < len(curves):
            continue
        if len(raw) != len(curves):
            raise InputError(f"{path}:{first}-{ln}: expected {len(curves)} fields, got {len(raw)}")
        try:
            values = tuple(map(number, raw))
        except ValueError as e:
            raise InputError(f"{path}:{first}-{ln}: {e}") from e
        if values[0] == null:
            raise InputError(f"{path}:{first}: NULL depth")
        records.append(Record(values[0], tuple(raw), values, first, ln))
        raw = []
    if raw:
        raise InputError(f"{path}:{first}: incomplete wrapped record")
    if records[0].depth != limits["STRT"] or records[-1].depth != limits["STOP"]:
        raise InputError(f"{path}: STRT/STOP disagree with first/last observation")
    direction = limits["STOP"] - limits["STRT"]
    for a,b in zip(records, records[1:]):
        delta = b.depth - a.depth
        if delta * direction <= 0 or (limits["STEP"] and delta != limits["STEP"]):
            raise InputError(f"{path}:{b.first}: nonmonotone/duplicate index or inconsistent STEP")
    return Log(path, sha256(blob).hexdigest(), header, curves, null, records)
