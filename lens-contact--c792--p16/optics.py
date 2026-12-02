"""Thin-lens focus intervals. All internal physical lengths are millimetres."""
from dataclasses import dataclass
import math
import re

UNITS = {"mm": 1.0, "cm": 10.0, "m": 1000.0, "in": 25.4, "ft": 304.8}
TOKEN = re.compile(r"([+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)\s*(mm|cm|m|in|ft)")


def length(value, name, allow_inf=False):
    if isinstance(value, str):
        value = value.strip().lower()
        if allow_inf and value in {"inf", "infinity", "∞"}:
            return math.inf
        match = TOKEN.fullmatch(value)
        if match:
            result = float(match[1]) * UNITS[match[2]]
            if 0.000001 <= result <= 1e15:
                return result
    raise ValueError(f"{name} needs a positive length with mm, cm, m, in or ft"
                     + (" or 'inf'" if allow_inf else ""))


def number(value, name, low, high):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not low <= value <= high:
        raise ValueError(f"{name} must be a number from {low:g} to {high:g}")
    return float(value)


@dataclass(frozen=True)
class Setup:
    f: float
    capture: float
    print_width: float
    viewing: float
    acuity: float
    focus: float
    near: float
    far: float
    stops: tuple
    unit: str
    automatic: bool = False

    @property
    def print_coc(self):
        return 2 * self.viewing * math.tan(math.radians(self.acuity/60) / 2)

    @property
    def coc(self):
        return self.print_coc * (self.capture / self.print_width)

    @property
    def extension(self):
        return 0 if math.isinf(self.focus) else self.f**2 / (self.focus - self.f)


def load_setup(data):
    fields = {"focal_length", "capture_width", "print_width", "viewing_distance", "acuity_arcmin",
              "focus", "subject_near", "subject_far", "stops", "distance_unit"}
    if not isinstance(data, dict) or set(data) != fields:
        raise ValueError("use these exact setting names: " + ", ".join(sorted(fields)))
    f, capture, printed, view = [length(data[k], k) for k in
                                ("focal_length", "capture_width", "print_width", "viewing_distance")]
    near = length(data["subject_near"], "subject_near")
    far = length(data["subject_far"], "subject_far", True)
    automatic = isinstance(data["focus"], str) and data["focus"].strip().lower() == "auto"
    # Equalize the two endpoint blur diameters in reciprocal object distance.
    focus = 2*near/(1 + near/far) if automatic else length(data["focus"], "focus", True)
    if min(near, focus) <= f or far < near:
        raise ValueError("focus and both subject distances must exceed focal length; near must be <= far")
    if not isinstance(data["stops"], list) or not 1 <= len(data["stops"]) <= 8:
        raise ValueError("provide one to eight available stops")
    stops = tuple(sorted({number(n, "stop", 0.5, 256) for n in data["stops"]}))
    acuity = number(data["acuity_arcmin"], "acuity_arcmin", 0.05, 60)
    unit = data["distance_unit"]
    if not isinstance(unit, str) or unit not in UNITS:
        raise ValueError("distance_unit must be mm, cm, m, in or ft")
    setup = Setup(f, capture, printed, view, acuity, focus, near, far, stops, unit, automatic)
    if setup.coc * max(stops) >= f:
        raise ValueError("print blur threshold must be smaller than the smallest pupil diameter")
    return setup


@dataclass(frozen=True)
class Band:
    stop: float
    near: float
    far: float
    hyperfocal: float
    covers: bool


def band(setup, stop):
    f, s = setup.f, setup.focus
    h0 = f*f / (stop * setup.coc)
    h = h0 + f
    if math.isinf(s):
        near, far = h0, math.inf
    else:
        near = h0 / (1 + (h0 - f) / s)
        far = math.inf if s >= h else h0 * (s / (h - s))
    return Band(stop, near, far, h, near <= setup.near and setup.far <= far)


def bands(setup):
    return [band(setup, n) for n in setup.stops]


def focus_window(setup, stop):
    """Inversion of the far and near endpoint blur inequalities for focus distance."""
    k = setup.f**2 / (stop * setup.coc)
    closest = (k + setup.f) / (1 + k/setup.far)
    farthest = math.inf if setup.near >= k else (k-setup.f)*setup.near/(k-setup.near)
    return closest, farthest


def minimum_stop(setup):
    """Continuous f-number at the minimax setting; a single point needs no defocus budget."""
    ratio = setup.near/setup.far
    return setup.f**2 * (1-ratio) / (setup.coc*(2*setup.near-setup.f*(1+ratio)))


def sample_report(setup, rows):
    def mm(value):
        return value if math.isfinite(value) else "inf"

    selected = next((r for r in rows if r.covers), None)
    window = [mm(v) for v in focus_window(setup, selected.stop)] if selected else None
    return {
        "focus_mode": "auto" if setup.automatic else "fixed",
        "selected_stop_focus_window_mm": window,
        "minimum_f_number_with_optimal_focus": minimum_stop(setup),
        "model": "symmetric thin lens; geometric defocus diameter",
        "sensor_blur_diameter_mm": setup.coc, "print_blur_diameter_mm": setup.print_coc,
        "enlargement": setup.print_width / setup.capture, "extension_from_infinity_mm": setup.extension,
        "focus_mm": mm(setup.focus), "subject_interval_mm": [setup.near, mm(setup.far)],
        "widest_covering_f_number": selected.stop if selected else None,
        "bands": [dict(f_number=r.stop, near_mm=r.near, far_mm=mm(r.far),
                       hyperfocal_mm=r.hyperfocal, covers_subject=r.covers) for r in rows],
    }
