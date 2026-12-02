"""2-D, real-pressure, periodic plane-wave teaching model."""
import numpy as np


def arrival_offsets(positions, angles_deg, speed):
    """Rows are candidate directions, columns are microphone arrivals in seconds."""
    angles = np.radians(np.atleast_1d(angles_deg))
    directions = np.column_stack((np.cos(angles), np.sin(angles)))
    return -(directions @ np.asarray(positions).T) / speed


def synthesize(positions, angle_deg, speed, fs, length, components):
    times = np.arange(length) / fs
    taus = arrival_offsets(positions, angle_deg, speed)[0]
    local_times = times[None, :] - taus[:, None]
    pressure = np.zeros_like(local_times)
    for hz, amplitude, phase in components:
        pressure += amplitude * np.cos(2 * np.pi * hz * local_times + phase)
    return pressure


def scan(pressure, positions, angles, speed, fs, integer=False):
    """Beam power (pressure squared), via one-sided Parseval weights."""
    n = pressure.shape[1]
    all_spectra = np.fft.rfft(pressure, axis=1) / n
    frequencies = np.fft.rfftfreq(n, 1 / fs)
    # Numerical leakage from bin-centered noiseless synthesis is negligible.
    # Keep the DC/Nyquist singleton bins correctly weighted for general inputs.
    energy = np.sum(abs(all_spectra)**2, axis=0)
    active = energy > energy.max() * 1e-24
    weights = np.full(frequencies.size, 2.)
    weights[0] = 1.
    if n % 2 == 0:
        weights[-1] = 1.
    spectra = all_spectra[:, active]
    freq = frequencies[active]
    offsets = arrival_offsets(positions, angles, speed)
    if integer:
        # Anchor to a microphone before quantizing. A map-origin translation
        # contributes only a common phase and cannot change measured beam power.
        baseline = np.asarray(positions) - np.asarray(positions)[0]
        delay_samples = arrival_offsets(baseline, angles, speed) * fs
        # Stabilize exact half-sample ties against metre-coordinate roundoff.
        twice = 2 * delay_samples
        nearest = np.rint(twice)
        delay_samples = np.where(abs(twice - nearest) < 1e-12, nearest / 2, delay_samples)
        offsets = np.rint(delay_samples) / fs
    power = np.empty(len(angles))
    for start in range(0, len(angles), 16):
        taus = offsets[start:start + 16]
        phasors = np.exp(2j * np.pi * taus[:, :, None] * freq)
        beams = np.mean(phasors * spectra, axis=1)
        power[start:start + 16] = (abs(beams)**2) @ weights[active]
    return power


def oracle(positions, angles, truth, speed, components):
    """Pairwise real-valued array factor, independent of sample/DFT machinery."""
    pos = np.asarray(positions)
    th = np.deg2rad(angles)
    actual = np.deg2rad(truth)
    dx = np.cos(th) - np.cos(actual)
    dy = np.sin(th) - np.sin(actual)
    result = np.zeros_like(dx)
    for hz, amplitude, _ in components:
        interference = np.full_like(dx, len(pos))
        for i, first in enumerate(pos):
            for second in pos[:i]:
                x, y = first - second
                cycles = hz / speed * (x * dx + y * dy)
                interference += 2 * np.cos(2 * np.pi * cycles)
        result += amplitude**2 / 2 * interference / len(pos)**2
    return result
