"""Analytic lattice oracle for an idealized optical/acoustic siren disc.

A revolution has 720 integer angular ticks. An aperture produces a rounded
four-tick pressure envelope. This is a periodicity and spectrum check, not a
physical model of turbulent airflow.
"""
import json
import math

import numpy as np


TICKS = 720
REVOLUTIONS_PER_SECOND = 10
SAMPLES_PER_TICK = 4


def examine(name, holes):
    positions = set(holes)
    if len(positions) != len(holes):
        raise ValueError("Overlapping hole centres")
    # A true rotation must carry the first hole onto another hole. Check each
    # possible carry against every aperture, independently of the sampled PCM.
    shifts = sorted({(h - holes[0]) % TICKS or TICKS for h in holes})
    periodic_shift = next(s for s in shifts
                          if {(h + s) % TICKS for h in holes} == positions)
    angles = np.arange(TICKS * SAMPLES_PER_TICK) / SAMPLES_PER_TICK
    wave = np.zeros(len(angles))
    for hole in holes:
        distance = (angles - hole + TICKS / 2) % TICKS - TICKS / 2
        inside = np.abs(distance) < 2
        wave[inside] += 0.5 + 0.5 * np.cos(math.pi * distance[inside] / 2)
    error = float(np.max(np.abs(np.roll(wave, periodic_shift * SAMPLES_PER_TICK) - wave)))
    if error > 1e-12:
        raise AssertionError("Pressure trace disagrees with rotational symmetry")
    amplitudes = np.abs(np.fft.rfft(wave - wave.mean()))
    peak = int(np.argmax(amplitudes[1:]) + 1)
    return dict(pattern=name, holes=len(holes), rotation_ticks=periodic_shift,
                geometric_hz=TICKS * REVOLUTIONS_PER_SECOND / periodic_shift,
                strongest_hz=peak * REVOLUTIONS_PER_SECOND, max_repeat_error=error)


def main():
    uniform = list(range(0, TICKS, 30))
    clusters = [90 * group + offset for group in range(8) for offset in (0, 26, 52)]
    broken = list(clusters)
    broken[-1] += 1
    result = [examine("24 equally spaced", uniform),
              examine("36 equally spaced", list(range(0, TICKS, 20))),
              examine("eight triplets", clusters),
              examine("one shifted hole", broken)]
    assert [row["geometric_hz"] for row in result] == [240, 360, 80, 10]
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
