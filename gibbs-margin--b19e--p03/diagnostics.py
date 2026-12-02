"""Continuous-domain diagnostics for a finite Fourier reconstruction."""
import numpy as np

from gibbs import pulse_coefficients, weights


def continuum_metrics(row):
    """Bound unsampled excursion and compute integrated squared error.

    The interpolation bound is analytic in exact arithmetic. Values here are
    evaluated in float64, without directed-rounding guarantees.
    """
    duty, budget, points = row["duty"], row["budget"], row["points"]
    modes = pulse_coefficients(duty, budget)
    gain = weights(row["method"], budget)
    omega = 2 * np.pi * np.arange(1, budget + 1)
    max_curvature = 2 * np.sum(omega**2 * abs(modes * gain))
    excursion_gap = float(max_curvature / (8 * points**2))
    # Orthogonality splits error into discarded modes and attenuation of kept modes.
    power = 2 * np.abs(modes)**2
    hard_mse = duty * (1 - duty) - np.sum(power)
    taper_penalty = np.sum(power * (1 - gain)**2)
    return {
        "excursion_lower": row["excursion"],
        "excursion_upper": row["excursion"] + excursion_gap,
        "grid_error_bound": excursion_gap,
        "mean_squared_error": float(hard_mse + taper_penalty),
        "in_band_mse_penalty": float(taper_penalty),
    }
