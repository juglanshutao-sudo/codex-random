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
