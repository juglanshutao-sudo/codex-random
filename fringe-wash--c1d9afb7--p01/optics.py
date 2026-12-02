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


def band_reference(film, tail_goal=1e-13, max_terms=4096):
    """Fourier integration for a rectangular wavenumber band.

    The reported bound is for series truncation in exact arithmetic. Phases are
    reduced as rational turns before conversion to float, preserving the
    fractional part when the input optical thickness contains many periods.
    """
    from fractions import Fraction

    if not math.isfinite(tail_goal) or tail_goal <= 0 or type(max_terms) is not int or max_terms < 1:
        raise ValueError("require positive tail_goal and positive integer max_terms")
    center = 2 * Fraction(film.n1) * Fraction(film.thickness_nm) / Fraction(film.lambda0_nm)
    span = center * Fraction(film.bandwidth)
    u, _ = interface(film.n0, film.n1)
    v, _ = interface(film.n1, film.ns)
    a = -u * v
    rho = abs(a)
    if rho >= 1:
        raise ValueError("interface contrast exceeds floating-point resolution")
    ir, it = incoherent(film)
    width = float(span)
    envelope = min(1.0, 2 * it * rho / (1 - rho))
    if width:
        envelope = min(envelope, (2 * it * -math.log1p(-rho) / math.pi) / width)
    # For an integral number of positive periods every oscillatory term vanishes.
    if rho == 0 or (span > 0 and span.denominator == 1):
        return {"R": ir, "terms": 0, "truncation_bound": 0.0,
                "incoherent_gap_bound": envelope}
    center_turn = center % 1
    span_mod_two = span % 2
    corrections = []
    power = a
    for k in range(1, max_terms + 1):
        cosine = math.cos(math.tau * float((k * center_turn) % 1))
        half_span = math.pi * (k * width)
        if half_span < 1e-8:
            sinc = 1.0
        else:
            sinc = math.sin(math.pi * float((k * span_mod_two) % 2)) / half_span
        corrections.append(power * cosine * sinc)
        power *= a
        tail = 2 * it * abs(power) / (1 - rho)
        if width > 0:
            tail *= min(1.0, (1 / (math.pi * (k + 1))) / width)
        if tail <= tail_goal:
            break
    return {"R": ir - 2 * it * math.fsum(corrections), "terms": k,
            "truncation_bound": tail, "incoherent_gap_bound": envelope}
