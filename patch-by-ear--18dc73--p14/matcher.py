"""All feature extraction, inference and confidence checks operate on audio only."""
from pathlib import Path
import numpy as np
from instrument import KEYS, HIGH, LOW, NOTES, RATE, freq, render

HARM = np.arange(1, 9)
SEGMENT = slice(int(.19 * RATE), int(.39 * RATE))
WINDOW = np.hanning(SEGMENT.stop - SEGMENT.start)
HANN = np.hanning(256)
RATIO_CENTRES = np.geomspace(.40, 18., 24)


def spectral_shape(ratios):
    # Dimensionless log magnitude of a unit saw's h=2..8, relative to h=1.
    ratios = np.atleast_1d(ratios)[:, None]
    response = 1 / np.sqrt(1 + (HARM / ratios) ** 8)
    return np.log(np.maximum(response[:, 1:] / response[:, :1], .0008))


REFERENCE = spectral_shape(RATIO_CENTRES)


def analyze(x):
    peak = np.max(abs(x))
    if peak < .003:
        raise ValueError('Too little signal to measure a stable fundamental.')
    windowed = x[SEGMENT] * WINDOW
    spectrum = abs(np.fft.rfft(windowed, 8192))
    k = np.argmax(spectrum[1:]) + 1
    if k >= len(spectrum) - 1 or spectrum[k] < .001:
        raise ValueError('No stable sustained pitch.')
    v = np.log(np.maximum(spectrum[k-1:k+2], 1e-12))
    sub = .5 * (v[0] - v[2]) / min(-1e-10, v[0] - 2*v[1] + v[2])
    f0 = (k + sub) * RATE / 8192
    midi = 69 + 12 * np.log2(f0 / 440.)
    note = int(round(midi))
    if note not in NOTES or abs(midi - note) > .20:
        raise ValueError('Sustained pitch is outside MIDI 48–72 or more than 20 cents off grid.')
    indices = np.arange(SEGMENT.start, SEGMENT.stop)
    fundamental = np.exp(-2j * np.pi * freq(note) * indices / RATE)
    harmonics = np.array([sum_complex(windowed, fundamental ** int(h)) for h in HARM])
    phase = float((np.angle(harmonics[0]) + np.pi / 2) % (2*np.pi))
    ratios = abs(harmonics[1:]) / max(abs(harmonics[0]), 1e-10)
    shape = np.log(np.maximum(ratios * HARM[1:], .0008))
    distance = np.mean((shape - REFERENCE) ** 2, axis=1)
    proximity = np.exp(-distance / .20)
    env = np.sqrt(np.mean(x.reshape(-1, 120) ** 2, axis=1))
    env = np.clip(env / max(np.mean(env[20:38]), 1e-9), 0., 1.5)
    features = np.r_[np.log(freq(note)), env[:18], env[40:77], env[:18]**2,
                     env[40:77]**2, shape, proximity]
    return features, note, float(peak), phase, float(ratios[0])


def sum_complex(a, b):
    return np.dot(a, b)


def magnitude_frames(x):
    frames = np.lib.stride_tricks.sliding_window_view(x, 256)[::128]
    return abs(np.fft.rfft(frames * HANN))


def discrepancy(x, y):
    a, b = magnitude_frames(x), magnitude_frames(y)
    a /= max(np.linalg.norm(a), 1e-10)
    b /= max(np.linalg.norm(b), 1e-10)
    return float(np.linalg.norm(a - b))


def candidate(model, x):
    features, note, gain, phase, second_ratio = analyze(x)
    z = (features - model['mean']) / model['scale']
    raw = np.exp(z @ model['weights'] + model['intercept'])
    params = np.clip(raw, LOW, HIGH)
    preview = render(params, note, gain, phase)
    residual = discrepancy(x, preview)
    return params, note, gain, phase, preview, residual, second_ratio


def infer(model, x):
    try:
        p, note, gain, phase, y, residual, second = candidate(model, x)
    except ValueError as err:
        return {'status': 'abstained', 'reasons': [str(err)]}, None
    reasons = []
    if second < model['second_min']:
        reasons.append('Second harmonic is too weak to identify the cutoff reliably.')
    if residual > model['residual_max']:
        reasons.append('Reconstructed spectrum and envelope exceed the calibrated residual.')
    report = {'status': 'abstained' if reasons else 'matched', 'reasons': reasons,
              'residual': residual, 'residual_max': float(model['residual_max']),
              'second_harmonic_ratio': second, 'second_ratio_min': float(model['second_min'])}
    if reasons:
        return report, None
    report['preset'] = {'voice': 'saw12-lp4-ar-v1', **dict(zip(KEYS, p.tolist())),
                        'midi': note, 'peak': min(1., gain), 'phase_rad': phase}
    return report, y
