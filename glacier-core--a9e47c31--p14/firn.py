"""A one-square-metre dry firn column. SI units throughout."""
import csv
from dataclasses import dataclass, fields, replace
from math import exp, expm1, isfinite
from pathlib import Path

WATER = 1000.0
ICE = 917.0


@dataclass(frozen=True)
class Year:
    year: int
    accumulation_m_we: float
    fresh_density_kg_m3: float
    k_per_year: float

    @property
    def mass(self):
        return self.accumulation_m_we * WATER

    @property
    def fresh_height(self):
        return self.mass / self.fresh_density_kg_m3

    @property
    def pore_height(self):
        return self.fresh_height - self.mass / ICE


@dataclass(frozen=True)
class Budget:
    year: int
    deposited_kg_m2: float
    column_mass_kg_m2: float
    fresh_thickness_m: float
    shortening_m: float
    pore_height_m: float
    end_depth_m: float


@dataclass(frozen=True)
class Layer:
    year: int
    top_m: float
    base_m: float
    age_top_yr: int
    age_base_yr: int
    density_kg_m3: float
    mass_kg_m2: float
    accumulation_m_we: float


@dataclass(frozen=True)
class Slice:
    year: int
    top_m: float
    base_m: float
    age_top_yr: float
    age_base_yr: float
    mass_kg_m2: float


def read_history(path: Path):
    required = [f.name for f in fields(Year)]
    rows = []
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, strict=True)
        if sorted(reader.fieldnames or []) != sorted(required):
            raise ValueError("CSV needs exactly these headers: " + ", ".join(required))
        for raw in reader:
            try:
                if None in raw or any(v is None for v in raw.values()):
                    raise ValueError("wrong number of fields")
                item = Year(int(raw['year']), *(float(raw[key]) for key in required[1:]))
                if not all(isfinite(v) for v in (item.accumulation_m_we, item.fresh_density_kg_m3, item.k_per_year)):
                    raise ValueError("use finite values")
                if item.accumulation_m_we < 0 or item.k_per_year < 0:
                    raise ValueError("accumulation and k must be nonnegative")
                if not 0 < item.fresh_density_kg_m3 <= ICE:
                    raise ValueError(f"fresh density must be within (0, {ICE:g}] kg/m³")
                if rows and item.year != rows[-1].year + 1:
                    raise ValueError("years must increase by one; enter a zero for a known hiatus")
            except (TypeError, ValueError) as exc:
                raise ValueError(f"{path}, line {reader.line_num}: {exc}") from exc
            rows.append(item)
    if not rows or not any(r.accumulation_m_we > 0 for r in rows):
        raise ValueError("at least one year must contain deposited material")
    return rows


def simulate(rows):
    """Advance the aggregate budget. Build the final layers by a reverse pass."""
    budgets = []
    mass = air = 0.0
    for r in rows:
        mass += r.mass
        available = air + r.pore_height
        shortening = available * -expm1(-r.k_per_year)
        air = available * exp(-r.k_per_year)
        height = mass / ICE + air
        if not isfinite(height):
            raise ValueError(f"year {r.year}: column exceeds numeric depth range")
        budgets.append(Budget(r.year, r.mass, mass, r.fresh_height, shortening, air, height))
    layers = []
    depth = exposure = 0.0
    for r in reversed(rows):
        exposure += r.k_per_year
        if r.accumulation_m_we == 0:
            continue
        thickness = r.mass / ICE + r.pore_height * exp(-exposure)
        base = depth + thickness
        if base <= depth or not isfinite(base):
            raise ValueError(f"year {r.year}: layer unresolvable at this depth")
        age = rows[-1].year - r.year
        layers.append(Layer(r.year, depth, base, age, age+1, r.mass/thickness,
                            r.mass, r.accumulation_m_we))
        depth = base
    # Use the layered geometry as the canonical interface depth in both exports.
    # Forward and reverse summation can differ by a few floating-point units.
    budgets[-1] = replace(budgets[-1], end_depth_m=depth)
    return budgets, layers


def sample(layers, top, base):
    if not (0 <= top < base <= layers[-1].base_m):
        raise ValueError(f"interval must satisfy 0 ≤ top < base ≤ {layers[-1].base_m!r} m")
    slices = []
    for layer in layers:
        lo, hi = max(top, layer.top_m), min(base, layer.base_m)
        if hi <= lo:
            continue
        thickness = layer.base_m - layer.top_m
        young = layer.age_top_yr + (lo-layer.top_m)/thickness
        old = layer.age_top_yr + (hi-layer.top_m)/thickness
        slices.append(Slice(layer.year, lo, hi, young, old, layer.mass_kg_m2*((hi-lo)/thickness)))
    return slices
