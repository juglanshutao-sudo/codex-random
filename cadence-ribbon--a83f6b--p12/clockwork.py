"""Continuous beat clocks used by the three scores."""

from math import pi, sin

RATE = 44100


def frame_at(beat, beats, drift, duration):
    """Nearest sample to an integer crossing of N*u + d*sin(pi*u)^2."""
    if not (0 <= beat <= beats and beats > abs(drift) * pi and duration > 0):
        raise ValueError("phase clock must be increasing and beat must be in range")
    lo, hi = 0.0, 1.0
    for _ in range(50):
        u = (lo + hi) / 2
        if beats * u + drift * sin(pi * u)**2 < beat:
            lo = u
        else:
            hi = u
    return round((lo + hi) / 2 * duration * RATE)
