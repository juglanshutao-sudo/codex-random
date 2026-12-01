"""Deterministic pencil/paper contact synthesizer. Geometry in mm, time in s."""
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
from scipy.signal import butter, sosfilt

RATE = 32000
CONTROL = 400


@dataclass(frozen=True)
class Pencil:
    name: str
    pan: float
    grain: float
    band: tuple
    gain: float


PENCILS = (
    Pencil("HB", -.58, 1.0, (470, 2800), .92),
    Pencil("2H", .63, .65, (1300, 4700), .84),
    Pencil("B", -.12, 1.35, (250, 1600), .91),
    Pencil("6B", .24, 2.15, (105, 920), .80),
)


@lru_cache(maxsize=8)
def surface(seed):
    rng = np.random.default_rng(seed)
    return rng.standard_normal((4, 65536))


def gesture(knots, seconds):
    """PCHIP preserves directed corners and the notated pressure intervals."""
    n = round(seconds * RATE)
    control_t = np.linspace(0, seconds, max(3, int(np.ceil(seconds * CONTROL)) + 1))
    k = np.asarray(knots, dtype=float)
    curve = PchipInterpolator(k[:, 0] * seconds, k[:, 1:], axis=0)(control_t)
    x, y, p = curve.T
    vx, vy = np.gradient(x, control_t), np.gradient(y, control_t)
    speed = np.hypot(vx, vy)
    # Measure the angle swept in a 25 ms local window. This also catches a
    # reversal along a straight line, where signed curvature is undefined.
    dt = control_t[1] - control_t[0]
    width = max(1, round(.0125 / dt))
    ii = np.arange(len(x))
    left, right = np.maximum(0, ii - width), np.minimum(ii + width, ii[-1])
    dot = vx[left] * vx[right] + vy[left] * vy[right]
    norm = speed[left] * speed[right]
    cos = np.divide(dot, norm, out=np.ones_like(dot), where=norm > 1e-8)
    turn = gaussian_filter1d(np.arccos(np.clip(cos, -1, 1)) / np.pi, max(.2, .012 / dt))
    t = np.arange(n) / RATE
    return [np.interp(t, control_t, value) for value in (x, y, p, speed, turn)]


def paper_noise(x, y, grain, seed):
    table = surface(seed)
    # Four differently oriented fibres inhabit the same fixed page. Returning
    # to the same physical point samples precisely the same microgeometry.
    result = np.zeros_like(x)
    for lane, (spacing, angle, level) in enumerate((
            (.067, .13, .50), (.031, 1.17, .44),
            (.013, -.74, .32), (.0062, .72, .20))):
        pos = (x * np.cos(angle) + y * np.sin(angle)) / (spacing * grain)
        i = np.floor(pos).astype(np.int64)
        frac = pos - i
        profile = table[lane]
        result += level * ((1 - frac) * profile[i % len(profile)] +
                           frac * profile[(i + 1) % len(profile)])
    return result


def contact(knots, seconds, pencil=PENCILS[0], seed=2591, turn_gain=1.0, *, with_contact_mask=False):
    x, y, pressure, speed, turn = gesture(knots, seconds)
    paper = paper_noise(x, y, pencil.grain, seed)
    # Remove the DC component of the height profile and color the sounding
    # board. Two complementary components retain both drag and abrasive air.
    drag = sosfilt(butter(2, 100, "high", fs=RATE, output="sos"), paper)
    body = sosfilt(butter(2, pencil.band, "bandpass", fs=RATE, output="sos"), paper)
    grit = sosfilt(butter(2, 2900, "high", fs=RATE, output="sos"), paper)
    moving = np.tanh(speed / 16) ** .65
    envelope = pressure * moving
    t = np.arange(len(x)) / RATE
    edge = np.clip(np.minimum(t, seconds - t) / .012, 0, 1)
    edge = .5 - .5 * np.cos(np.pi * edge)
    shaft = .35 * drag + .76 * body + (.13 + 1.9 * turn_gain * turn) * grit
    # A short damped wooden contact is independent of the friction brightness.
    # Pressure still gates it, so zero pressure means a true pen lift.
    knock = .21 * np.exp(-t / .013) * np.sin(2 * np.pi * pencil.band[0] * .63 * t)
    # Radial load releases even when tangential speed briefly reaches zero.
    # This band of dry grain exposes a turnaround inside the ensemble.
    offset = int(round(37 * x[0] + 103 * y[0]))
    raw = surface(seed)[2, (offset + np.arange(len(t))) % 65536]
    release = sosfilt(butter(2, (1050, 3950), "bandpass", fs=RATE, output="sos"), raw)
    corner = .58 * turn_gain * turn * release
    signal = pencil.gain * edge * (envelope * shaft + pressure * (knock + corner))
    pan = np.clip(pencil.pan + .17 * (x - 45) / 60, -.96, .96)
    theta = (pan + 1) * np.pi / 4
    stereo = np.column_stack((signal * np.cos(theta), signal * np.sin(theta)))
    if with_contact_mask:
        return stereo, pressure > 0
    return stereo
