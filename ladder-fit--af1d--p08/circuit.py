"""Exact DC equations; resistance in ohms, voltage in volts, current in amperes."""
from dataclasses import dataclass
from fractions import Fraction as Q
from functools import cached_property
from typing import NamedTuple


class Band(NamedTuple):
    lo: Q | None
    nom: Q | None
    hi: Q | None


@dataclass(frozen=True)
class Part:
    sku: str
    ohm: Q
    tol_pct: Q
    qty: int
    max_mw: Q | None = None

    @cached_property
    def band(self):
        span = self.ohm * self.tol_pct / 100
        return Band(self.ohm - span, self.ohm, self.ohm + span)


def parallel(a, b):
    return a if b is None else a * b / (a + b)


class Metrics(NamedTuple):
    low_v: Q
    nom_v: Q
    high_v: Q
    peak_a: Q


def evaluate(supply, load, top, bottom):
    r1, r2 = top.band, bottom.band
    # The equivalent lower leg increases with either parallel resistance.
    low, nom, high = (parallel(r, l) for r, l in zip(r2, load))
    return Metrics(supply.lo * low / (r1.hi + low),
                   supply.nom * nom / (r1.nom + nom),
                   supply.hi * high / (r1.lo + high),
                   supply.hi / (r1.lo + low))

class PowerPeak(NamedTuple):
    mw: Q
    top: Q
    bottom: Q
    load: Q | None


def power_bounds(supply, load, top, bottom):
    """Match each resistor to the rest of the circuit, clipped to its range."""
    r1, r2 = top.band, bottom.band
    lower_leg = parallel(r2.lo, load.lo)
    matched_top = min(r1.hi, max(r1.lo, lower_leg))
    source_a = supply.hi / (matched_top + lower_leg)
    top_peak = PowerPeak(1000 * source_a**2 * matched_top, matched_top, r2.lo, load.lo)

    # Thevenin source at the bottom resistor, with that resistor removed.
    r_th = parallel(r1.lo, load.hi)
    v_th = supply.hi if load.hi is None else supply.hi * load.hi / (r1.lo + load.hi)
    matched_bottom = min(r2.hi, max(r2.lo, r_th))
    bottom_a = v_th / (r_th + matched_bottom)
    bottom_peak = PowerPeak(1000 * bottom_a**2 * matched_bottom, r1.lo, matched_bottom, load.hi)
    return top_peak, bottom_peak
