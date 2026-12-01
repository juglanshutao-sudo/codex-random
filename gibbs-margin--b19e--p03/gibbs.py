"""Finite Fourier sums on a one-turn period. All phase arguments use turns."""
import math

import numpy as np


METHODS = ("dirichlet", "fejer")


def pulse_coefficients(duty, budget):
    """Positive-frequency c_k for a unit pulse on 0 < x < duty."""
    k = np.arange(1, budget + 1)
    return duty * np.sinc(k * duty) * np.exp(-1j * np.pi * k * duty)


def weights(method, budget):
    if method == "dirichlet":
        return np.ones(budget)
    if method == "fejer":
        return 1 - np.arange(1, budget + 1) / (budget + 1)
    raise ValueError(f"unknown summation method {method!r}")


def synthesize(dc, coefficients, phase):
    values = np.full(np.shape(phase), dc, dtype=float)
    for k, c in enumerate(coefficients, start=1):
        if c != 0:
            theta = (2 * np.pi * k) * phase
            values += 2 * (c.real * np.cos(theta) - c.imag * np.sin(theta))
    return values


def crossing(phase, values, level):
    """Closest rising crossing to zero in the supplied plateau-center window."""
    starts = np.flatnonzero((values[:-1] <= level) & (values[1:] > level))
    crossings = []
    for i in starts:
        fraction = (level - values[i]) / (values[i + 1] - values[i])
        crossings.append(phase[i] + fraction * (phase[i + 1] - phase[i]))
    if values[-1] == level and values[-2] < level:
        crossings.append(phase[-1])
    return float(min(crossings, key=abs)) if crossings else None


def analyze(duty, budget, points, method):
    phase = np.arange(points) / points - 0.5
    coefficients = pulse_coefficients(duty, budget) * weights(method, budget)
    values = synthesize(duty, coefficients, phase)
    lo, hi = -(1 - duty) / 2, duty / 2
    inside = (phase > lo) & (phase < hi)
    edges = synthesize(duty, coefficients, np.array([lo, hi]))
    local_x = np.r_[lo, phase[inside], hi]
    local_y = np.r_[edges[0], values[inside], edges[1]]
    t10 = crossing(local_x, local_y, 0.1)
    t90 = crossing(local_x, local_y, 0.9)
    width = t90 - t10 if t90 is not None and t10 is not None and t90 >= t10 else None
    minimum, maximum = float(values.min()), float(values.max())
    return dict(duty=duty, budget=budget, points=points, method=method,
                minimum=minimum, maximum=maximum,
                excursion=max(0., maximum - 1, -minimum),
                crossing10=t10, crossing90=t90, width=width)


def compare_with_resolution(duty, budget, points, method):
    """Expose sub-grid width sensitivity when few samples resolve the highest mode."""
    row = analyze(duty, budget, points, method)
    reference_points = 64 * (budget + 1)
    if points >= reference_points:
        row["width_check"] = {"status": "single_grid", "points": points}
        return row
    fine = analyze(duty, budget, reference_points, method)
    found_both = row["width"] is not None and fine["width"] is not None
    row["width_check"] = {
        "status": "refined",
        "points": reference_points,
        "width": fine["width"],
        "delta_from_requested_grid": fine["width"] - row["width"] if found_both else None,
        "threshold_availability_agrees": (row["width"] is None) == (fine["width"] is None),
    }
    return row


def smooth_controls(budget, points, method):
    phase = np.arange(points) / points
    modes = np.zeros(budget, dtype=complex)
    modes[2] = -0.5j
    gain = weights(method, budget)
    actual = synthesize(0., modes * gain, phase)
    target = np.sin(6 * np.pi * phase)
    error = float(np.max(np.abs(actual - target)))
    expected = 0. if method == "dirichlet" else 3 / (budget + 1)
    constant = synthesize(1.75, np.zeros(budget) * gain, phase)
    return dict(budget=budget, points=points, method=method, sine_error=error,
                sine_prediction=expected, dc_error=float(np.max(np.abs(constant - 1.75))))


def independent_peak(budget):
    """Simpson integral of the closed-form spatial derivative, in radians."""
    if budget % 2 == 0:
        raise ValueError("the witness uses an odd highest harmonic")
    panels = 256
    end = math.pi / (budget + 1)
    h = end / panels

    def derivative(x):
        if x == 0:
            return (budget + 1) / math.pi
        return math.sin((budget + 1) * x) / (math.pi * math.sin(x))

    interior = math.fsum((4 if i % 2 else 2) * derivative(i * h)
                         for i in range(1, panels))
    return 0.5 + h * (derivative(0) + interior + derivative(end)) / 3
