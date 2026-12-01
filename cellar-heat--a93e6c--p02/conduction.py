"""Steady harmonic response of a plane wall. Phasors use exp(+i omega t)."""

import cmath
import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Wall:
    thickness: float = 0.18       # m
    conductivity: float = 0.72   # W / (m K)
    capacity: float = 1_512_000  # J / (m³ K)
    outside_film: float = 0.04   # m² K / W
    inside_film: float = 0.13    # m² K / W

    def __post_init__(self):
        physical = (self.thickness, self.conductivity, self.capacity)
        films = (self.outside_film, self.inside_film)
        if any(not math.isfinite(x) or x <= 0 for x in physical):
            raise ValueError("Wall thickness, conductivity and volumetric heat capacity must be finite and positive.")
        if any(not math.isfinite(x) or x < 0 for x in films):
            raise ValueError("Surface resistances must be finite and nonnegative.")

    @property
    def resistance(self):
        return self.thickness / self.conductivity

    @property
    def steady_gain(self):
        return 1 / (self.outside_film + self.resistance + self.inside_film)


def frequency(hours):
    if not math.isfinite(hours) or hours <= 0:
        raise ValueError("Period in hours must be finite and positive.")
    return (2 * math.pi / 3600) / hours


def exact(wall, omega):
    """Air-to-air cyclic transmittance, positive from outside to inside.

    Multiply the indoor state (Ri*q, q) backwards through the layer;
    then impose the outdoor driving temperature T_left + Ro*q_left = 1.
    """
    if omega == 0:
        return complex(wall.steady_gain)
    wave = cmath.sqrt(1j * omega * wall.capacity / wall.conductivity)
    z = wave * wall.thickness
    if z.real > 600:
        raise ValueError("The signal spans over 600 penetration depths and is below the supported dynamic range.")
    if abs(z) < 1e-3:
        # sinh(z)/z loses its O(omega) imaginary part at extreme periods
        # when formed via two nearly parallel complex numbers.
        y = 1j * omega * wall.capacity * wall.thickness * wall.resistance
        sinhc = 1 + y / 6 + y * y / 120
        a = 1 + y / 2 + y * y / 24
        b = wall.resistance * sinhc
        c = 1j * omega * wall.capacity * wall.thickness * sinhc
        return 1 / (b + a * (wall.outside_film + wall.inside_film)
                    + c * wall.outside_film * wall.inside_film)
    a = cmath.cosh(z)
    b = cmath.sinh(z) / (wall.conductivity * wave)
    c = wall.conductivity * wave * cmath.sinh(z)
    return 1 / (b + a * (wall.outside_film + wall.inside_film)
                + c * wall.outside_film * wall.inside_film)


def one_capacity(wall, omega):
    """Two half-wall resistances, each in series with its own surface film."""
    left = wall.outside_film + wall.resistance / 2
    right = wall.inside_film + wall.resistance / 2
    storage = wall.capacity * wall.thickness
    return 1 / (left + right + 1j * omega * storage * left * right)


@dataclass(frozen=True)
class GridResponse:
    outward_drive_flux: complex     # Flux entering wall at x=0
    indoor_flux: complex            # Flux leaving wall at x=L
    temperatures: tuple[complex, ...]
    balance_residual: float


def finite_volume(wall, omega, cells):
    """Cell-centred conservation equations with unit outdoor forcing."""
    if isinstance(cells, bool) or not isinstance(cells, int) or not 1 <= cells <= 4096:
        raise ValueError("Choose an integer grid size between 1 and 4096.")
    cell_r = wall.resistance / cells
    left_r = wall.outside_film + cell_r / 2
    g_right = 1 / (wall.inside_film + cell_r / 2)
    storage = 1j * omega * wall.capacity * wall.thickness / cells
    # Admit the load to the right of each cell centre. Keeping conductances
    # as passive series/parallel combinations avoids large pivot subtractions
    # when film resistance dominates an extremely conductive or thin wall.
    admittance = [0j] * cells
    admittance[-1] = storage + g_right
    for j in reversed(range(cells - 1)):
        load = admittance[j + 1]
        admittance[j] = storage + load / (1 + cell_r * load)
    temp = [1 / (1 + left_r * admittance[0])]
    for load in admittance[1:]:
        temp.append(temp[-1] / (1 + cell_r * load))
    q_out = admittance[0] * temp[0]
    q_in = g_right * temp[-1]
    stored = storage * sum(temp)
    residual = abs(q_out - q_in - stored) / max(abs(q_out), abs(q_in), abs(stored))
    return GridResponse(q_out, q_in, tuple(temp), residual)


def lag_hours(phasor, hours):
    """First peak after outdoor maximum, modulo a period."""
    if phasor == 0:
        raise ValueError("No measurable harmonic phase for a zero phasor.")
    return (-cmath.phase(phasor) / (2 * math.pi) % 1) * hours


def errors(predicted, reference, hours):
    # The argument of the quotient takes the shortest circular displacement.
    ratio = predicted / reference
    return {
        "abs_flux_error": abs(predicted - reference),
        "amplitude_error_pct": (abs(ratio) - 1) * 100,
        "lag_error_h": -cmath.phase(ratio) * hours / (2 * math.pi),
        "complex_error_pct": abs(ratio - 1) * 100,
    }
