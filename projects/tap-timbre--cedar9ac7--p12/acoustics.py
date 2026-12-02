"""Deterministic time alignment and normalized acoustic features for an impact."""
from math import gcd

import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly

SR = 16_000
PRE = 400
POST = 4000
BANDS = [0, 125, 250, 500, 1000, 2000, 3500, 5500, 8001]
NAMES = ([f"band{b}_{t}" for t in ("attack", "body", "tail") for b in range(len(BANDS)-1)]
         + [f"env{i}" for i in range(8)] + ["crest", "peak_offset", "flatness", "centroid"])


def read_wav(path):
    rate, x = wavfile.read(path)
    if x.ndim not in (1, 2) or not 2000 <= rate <= 192000:
        raise ValueError("expected mono or multichannel PCM WAV at 2–192 kHz")
    if len(x) < rate * .035 or len(x) > rate * 300:
        raise ValueError("WAV must be between 35 ms and 5 minutes")
    if np.issubdtype(x.dtype, np.integer):
        info = np.iinfo(x.dtype)
        offset = (info.max+1)/2 if info.min == 0 else 0
        scale = (info.max+1)/2 if offset else -float(info.min)
        x = (x.astype(np.float64) - offset) / scale
    else:
        x = x.astype(np.float64)
    if not np.isfinite(x).all():
        raise ValueError("WAV contains non-finite samples")
    if x.ndim == 2:
        x = x.mean(axis=1)
    if rate != SR:
        g = gcd(rate, SR)
        x = resample_poly(x, SR//g, rate//g)
    return x - np.median(x)


def locate(x, at=None):
    """Align to the largest upward change of 4 ms RMS; search ±90 ms around a label."""
    if at is not None and not (np.isfinite(at) and 0 <= at < len(x)/SR):
        raise ValueError("event time is outside the recording")
    lo = max(0, int((at-.09)*SR)) if at is not None else 0
    hi = min(len(x), int((at+.09)*SR)+1) if at is not None else len(x)
    step = 64
    part = x[lo:hi]
    part = np.pad(part, (0, (-len(part)) % step))
    rms = np.sqrt(np.mean(part.reshape(-1,step)**2, axis=1))
    delta = rms - np.concatenate(([0.], rms[:-1]))
    return lo + int(np.argmax(delta))*step


def clip(x, anchor):
    a, b = anchor-PRE, anchor+POST
    return np.pad(x[max(0,a):min(b,len(x))], (max(0,-a),max(0,b-len(x))))


def describe(s):
    post = s[PRE:]
    peak = np.max(np.abs(s))
    if peak < .00012:
        raise ValueError("event is silent or below the supported signal floor")
    s = s / peak
    post = s[PRE:]
    feats = []
    for a,b in [(0,384),(160,960),(800,3200)]:
        segment = post[a:b]
        spec = np.abs(np.fft.rfft(segment * np.hanning(len(segment)),4096))**2
        freq = np.fft.rfftfreq(4096,1/SR)
        energy = np.array([spec[(freq>=lo)&(freq<hi)].sum() for lo,hi in zip(BANDS,BANDS[1:])])
        feats.extend(np.log10(np.maximum(energy / max(energy.sum(), 1e-15), 1e-7)))
    for a,b in zip([0,80,160,320,640,1000,1600,2400], [80,160,320,640,1000,1600,2400,4000]):
        feats.append(np.log10(1e-5+np.sqrt(np.mean(post[a:b]**2))))
    spec = np.abs(np.fft.rfft(post[:1024]*np.hanning(1024)))+1e-9
    feats.extend([np.log10(1/(1e-5+np.sqrt(np.mean(post**2)))), np.argmax(abs(post))/len(post),
                  np.exp(np.log(spec).mean())/spec.mean(), np.average(np.linspace(0,1,len(spec)),weights=spec)])
    return np.round(feats, 6)


def event(x, at=None):
    anchor = locate(x, at)
    snippet = clip(x, anchor)
    return anchor/SR, snippet, describe(snippet)
