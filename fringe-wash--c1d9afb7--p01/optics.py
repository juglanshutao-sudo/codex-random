"""Lossless, isotropic single-film optics at normal incidence. Lengths are nm."""
import cmath
import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Film:
    n0: float
    n1: float
    ns: float
    thickness_nm: float
    lambda0_nm: float
    bandwidth: float

    def __post_init__(self):
        for name, value in vars(self).items():
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                raise ValueError(f"{name} must be a finite number")
        if min(self.n0, self.n1, self.ns, self.lambda0_nm) <= 0:
            raise ValueError("indices and center wavelength must be positive")
        if self.thickness_nm < 0 or not 0 <= self.bandwidth < 2:
            raise ValueError("require thickness_nm >= 0 and 0 <= bandwidth < 2")


def interface(ni, nt):
    return (ni - nt) / (ni + nt), 2 * ni / (ni + nt)


def phase_powers(film, sigma):
    r01, t01 = interface(film.n0, film.n1)
    r12, t12 = interface(film.n1, film.ns)
    phase = 2 * math.pi * film.n1 * film.thickness_nm * sigma
    single_pass = cmath.exp(1j * phase)
    round_trip = single_pass * single_pass
    denominator = 1 + r01 * r12 * round_trip
    reflection = (r01 + r12 * round_trip) / denominator
    transmission = t01 * t12 * single_pass / denominator
    return abs(reflection) ** 2, film.ns / film.n0 * abs(transmission) ** 2


def incoherent(film):
    r01 = interface(film.n0, film.n1)[0] ** 2
    r12 = interface(film.n1, film.ns)[0] ** 2
    # Returning internal rays make geometric round trips with power factor r01*r12.
    circulation = 1 / (1 - r01 * r12)
    reflection = r01 + (1 - r01) ** 2 * r12 * circulation
    transmission = (1 - r01) * (1 - r12) * circulation
    return reflection, transmission


def spectrum(film, samples):
    if type(samples) is not int or samples < 1:
        raise ValueError("samples must be a positive integer")
    count = samples if film.bandwidth else 1
    for i in range(count):
        offset = ((i + 0.5) / count - 0.5) * film.bandwidth
        sigma = (1 + offset) / film.lambda0_nm
        r, t = phase_powers(film, sigma)
        yield sigma, 1 / sigma, r, t


def summarize(film, samples):
    rows = list(spectrum(film, samples))
    r = math.fsum(row[2] for row in rows) / len(rows)
    t = math.fsum(row[3] for row in rows) / len(rows)
    ir, it = incoherent(film)
    cycles = 2 * film.n1 * film.thickness_nm / film.lambda0_nm * film.bandwidth
    return {
        "samples_requested": samples, "samples_used": len(rows),
        "roundtrip_cycles_in_band": cycles, "R": r, "T": t,
        "R_incoherent": ir, "T_incoherent": it, "delta_R": r - ir,
        "max_energy_error": max(abs(row[2] + row[3] - 1) for row in rows)
    }
