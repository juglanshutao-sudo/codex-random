"""Synthetic acquisition model and the experiment specified in PROTOCOL.md."""
from dataclasses import dataclass
from math import cos, exp, pi, sin
from random import Random
from statistics import fmean

from alignment import dtw, linear, error_stats

LENGTH = 96
SIGNALS = ("chirp", "periodic")
DRIFTS = (0, 6, 18)
NOISES = (0.0, 0.12, 0.40)
SEEDS = range(12)
METHODS = ("linear", "r4", "r8", "r16", "full")


@dataclass(frozen=True)
class Case:
    signal: str
    drift: int
    noise: float
    seed: int

    @property
    def direction(self):
        return 1 if self.seed % 2 == 0 else -1


def cases():
    for signal in SIGNALS:
        for drift in DRIFTS:
            for noise in NOISES:
                for seed in SEEDS:
                    yield Case(signal, drift, noise, seed)
    for seed in (0, 1):
        yield Case("flat", 18, 0.0, seed)


def acquire(case, *, direction=None):
    # Original grid uses seed parity. Passing a sign explicitly holds the same
    # latent waveform and sampled noise realizations fixed between directions.
    if direction is None:
        direction = case.direction
    if direction not in (-1, 1):
        raise ValueError("direction must be -1 or 1")
    # Independent, deterministically seeded streams per signal draw and sensor.
    shape = Random(3 * case.seed)
    ref_noise = Random(3 * case.seed + 1)
    query_noise = Random(3 * case.seed + 2)
    phase = shape.random() * 2 * pi
    peak = shape.uniform(.57, .73)

    def waveform(t):
        if case.signal == "chirp":
            return (sin(2*pi*(1.1*t + 3.4*t*t) + phase)
                    + .35*cos(2*pi*8.7*t - .4*phase)
                    + .8*exp(-((t-peak)/.045)**2))
        if case.signal == "periodic":
            return sin(2*pi*8*t + phase)
        if case.signal == "flat":
            return 0.0
        raise ValueError(f"unknown signal {case.signal!r}")

    last = LENGTH - 1
    truth = [j + direction * case.drift * sin(pi*j/last) for j in range(LENGTH)]
    truth[0], truth[-1] = 0.0, float(last)
    reference = [waveform(j/last) + case.noise * ref_noise.gauss(0, 1) for j in range(LENGTH)]
    query = [waveform(i/last) + case.noise * query_noise.gauss(0, 1) for i in truth]
    return reference, query, truth


def align(reference, query, method):
    if method == "linear":
        return linear(reference, query)
    if method not in METHODS:
        raise ValueError(f"unknown method {method!r}")
    return dtw(reference, query, None if method == "full" else int(method[1:]))


def measure(result, truth, method):
    predicted = result.reference_times(len(truth))
    mae, worst = error_stats(truth, predicted)
    radius = len(truth)-1 if method == "full" else 0 if method == "linear" else int(method[1:])
    floor = fmean(max(0.0, abs(g-j)-radius) for j, g in enumerate(truth))
    return {"method": method, "cells": result.cells, "path_length": len(result.path),
            "squared_cost": result.squared_cost, "mae": mae, "max_error": worst,
            "mae_lower_bound": floor}
