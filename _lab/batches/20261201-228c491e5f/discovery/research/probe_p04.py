"""Small paired probe for the effect of a loading ramp on relaxation arm moduli."""
import json
import math
import platform
import random
import statistics

SEED = 20261204
TAUS = (0.4, 4.0)
MODULI = (0.35, 1.2, 0.6)
TIMES = [0.0] + [0.04 * (16 / 0.04)**(j / 29) for j in range(30)]
NOISE_SD = 0.015
REPEATS = 16
SLICES = 512


def ramp_curve(duration):
    # Midpoint convolution of the step modulus with the applied constant rate.
    def modulus(t):
        return MODULI[0] + sum(w * math.exp(-t / tau) for w, tau in zip(MODULI[1:], TAUS))
    return [
        sum(modulus(t + (j + 0.5) * duration / SLICES) for j in range(SLICES)) / SLICES
        for t in TIMES
    ]


def amplitudes(values):
    # Centre to eliminate the intercept, then solve the two slope equations.
    columns = [[math.exp(-t / tau) for t in TIMES] for tau in TAUS]
    centred = [[x - statistics.mean(col) for x in col] for col in columns]
    def dot(a, b):
        return sum(x * y for x, y in zip(a, b))
    a, b = centred
    aa, ab, bb = dot(a, a), dot(a, b), dot(b, b)
    ay, by = dot(a, values), dot(b, values)
    det = aa * bb - ab**2
    fast, slow = (bb * ay - ab * by) / det, (aa * by - ab * ay) / det
    intercept = statistics.mean(values) - fast * statistics.mean(columns[0]) - slow * statistics.mean(columns[1])
    return [intercept, fast, slow]


def condition(duration, rng):
    signal = ramp_curve(duration)
    factors = [1.0 if duration == 0 else -math.expm1(-duration / tau) * tau / duration for tau in TAUS]
    fits = []
    for _ in range(REPEATS):
        values = [v + rng.gauss(0, NOISE_SD) for v in signal]
        step = amplitudes(values)
        corrected = [step[0], step[1] / factors[0], step[2] / factors[1]]
        fits.append({"step": step, "ramp": corrected})
    bias = {
        method: [
            statistics.mean(row[method][i] / MODULI[i] - 1 for row in fits)
            for i in (1, 2)
        ] for method in ("step", "ramp")
    }
    return {"duration_s": duration, "attenuation": factors, "mean_relative_bias": bias,
            "noiseless_normalized_stress": signal, "fits_MPa": fits}


if __name__ == "__main__":
    rng = random.Random(SEED)
    data = {"python": platform.python_version(), "os": platform.system(), "machine": platform.machine(),
            "seed": SEED, "tau_s": TAUS, "truth_equilibrium_fast_slow_MPa": MODULI,
            "final_strain": 0.01, "hold_times_s": TIMES, "normalized_noise_sd_MPa": NOISE_SD,
            "repeats_per_cell": REPEATS, "midpoint_slices": SLICES,
            "cells": [condition(t, rng) for t in (0.0, 0.5, 2.0)]}
    print(json.dumps(data, indent=2, allow_nan=False))
