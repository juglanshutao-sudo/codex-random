"""Render a fixed mono score. Integer stem summation leaves all cuts auditable."""
import argparse
import io
import json
import subprocess
import wave
from pathlib import Path

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.signal import butter, sosfilt

ROOT = Path(__file__).resolve().parents[1]


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def band(noise, fs, low, high):
    filt = butter(5, [low, high], fs=fs, btype="bandpass", output="sos")
    y = sosfilt(filt, noise)
    return y / np.sqrt(np.mean(y * y))


def render(score):
    fs = score["rate"]
    length = round(fs * score["duration_s"])
    full, brush, remote = [np.zeros(length) for _ in range(3)]
    f0 = np.zeros(length)
    rng = np.random.default_rng(score["seed"])

    for start, dur, strength, knots in score["phrases"]:
        i, n = round(start * fs), round(dur * fs)
        t = np.arange(n) / fs
        pos, pitch = np.array(knots).T
        # A breath approaches the pitch from below and opens into vibrato.
        midi = PchipInterpolator(pos, pitch)(t / dur)
        midi += .075 * np.sin(2*np.pi*(4.65*t+.10*t*t)) * smooth(t/.49)
        midi += .023 * np.sin(2*np.pi*.71*t + start)
        freq = 440 * 2 ** ((midi-69)/12)
        f0[i:i+n] = freq
        phi = 2*np.pi*np.cumsum(freq)/fs
        air = band(rng.normal(size=n), fs, 1650, 4950)
        env = smooth(t/.080) * smooth((dur-t)/.115)
        pressure = .91 + .065*np.sin(2*np.pi*t/dur-.4) + .022*np.sin(2*np.pi*2.3*t)
        voice = np.sin(phi) + (.11+.026*np.cos(2*np.pi*t/dur))*np.sin(2*phi+.2)
        voice += .030*np.sin(3*phi-.3) + air*(.034 + .085*np.exp(-t/.125))
        full[i:i+n] += .155 * strength * env * pressure * voice

    cut = full.copy()
    for name, a, b, strength in score["gaps"]:
        i, j = round(a*fs), round(b*fs)
        ramp = round(.005*fs)
        cut[i-ramp:i] *= smooth(np.arange(ramp, 0, -1) / ramp)
        cut[j:j+ramp] *= smooth(np.arange(ramp) / ramp)
        cut[i:j] = 0
        if strength == 0:
            continue
        # Before contact, the brush has already reached the surface. Its
        # plateau covers the deletion. The same bristle impulses drive both bands.
        front, back = round(.105*fs), round(.123*fs)
        n = j-i+front+back
        t = np.arange(n)/fs
        center = np.median(f0[i:j])
        raw = rng.normal(size=n)
        grain = band(raw, fs, center*.76, center*1.29)
        rim = band(raw, fs, 1700, 3600)
        far = band(raw, fs, 2450, 4550)
        movement = (.94+.052*np.cos(2*np.pi*(14*t+3*t*t))+.035*np.sin(2*np.pi*48*t))
        env = smooth(t/(front/fs)) * smooth((n/fs-t)/(back/fs)) * movement
        near = strength * (.90*grain + .13*rim) * env
        away = far * env
        # Match physical RMS inside the tested deletion interval.
        sl = slice(front, n-back)
        away *= np.sqrt(np.mean(near[sl]**2)/np.mean(away[sl]**2))
        brush[i-front:j+back] += near
        remote[i-front:j+back] += away

    for k, (start, dur, strength, strike) in enumerate(score["surface"]):
        i, n = round(start*fs), round(dur*fs)
        t = np.arange(n)/fs
        x = t/dur
        noise = rng.normal(size=n)
        env = smooth(x/.17)*smooth((1-x)/.32) * (.53+.45*np.sin(np.pi*x))
        friction = (.75*band(noise,fs,330,1460) + .38*band(noise,fs,2400,5500))
        bristles = (.78+.14*np.cos(2*np.pi*(22*t+13*t*t))+.09*np.cos(2*np.pi*49*t))
        swish = strength * friction * bristles * env
        if strike:
            ring = np.zeros(n)
            for hz, decay, weight in [(173, .095, 1.0), (316, .055, .40), (492, .027, .24)]:
                ring += weight*np.sin(2*np.pi*(hz+3*(k%3))*t)*np.exp(-t/decay)
            swish += strength*2.8*ring*smooth(t/.004)*smooth((dur-t)/.035)
        brush[i:i+n] += swish
        remote[i:i+n] += swish

    # Single gain for every release, quantization before any mixing.
    variants = [full, cut, brush, full+brush, cut+brush, cut+remote]
    gain = 32767 * .83 / max(np.max(np.abs(v)) for v in variants)
    full, cut, brush, remote = [np.rint(v*gain).astype(np.int32)
                                for v in [full, cut, brush, remote]]
    tracks = dict(mix=cut+brush, cut=cut, brush=brush, full=full,
                  continuous=full+brush, remote=cut+remote)
    assert all(np.max(np.abs(pcm)) < 32767 for pcm in tracks.values())
    return tracks


def wav_bytes(pcm, fs):
    data = io.BytesIO()
    with wave.open(data, "wb") as out:
        out.setparams((1, 2, fs, 0, "NONE", "not compressed"))
        out.writeframes(pcm.astype('<i2').tobytes())
    return data.getvalue()


FILES = {"mix":"audio/bridge.wav","cut":"audio/stems/whistle-cut.flac",
         "brush":"audio/stems/brush.flac","full":"audio/controls/whistle-continuous.flac",
         "continuous":"audio/controls/continuous-under-brush.flac",
         "remote":"audio/controls/remote-brush.flac"}


def save(path, pcm, fs):
    path.parent.mkdir(parents=True, exist_ok=True)
    data = wav_bytes(pcm, fs)
    if path.suffix == ".wav":
        path.write_bytes(data)
    else:
        subprocess.run(["ffmpeg","-v","error","-y","-i","pipe:0","-map_metadata","-1",
                        "-c:a","flac","-compression_level","8",str(path)],input=data,check=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=ROOT)
    args = ap.parse_args()
    score = json.loads((ROOT / "score/bridge.json").read_text())
    tracks = render(score)
    fs = score["rate"]
    for key, name in FILES.items():
        save(args.out / name, tracks[key], fs)
    review = score["review"]
    i,j = [round(v*fs) for v in review["excerpt_s"]]
    rest = np.zeros(round(review["rest_s"]*fs), dtype=int)
    # Soften the edit boundaries only at the ends of each audition clip.
    samples = []
    for name in review["order"]:
        pcm = tracks[name][i:j].astype(float)
        n = round(.025*fs)
        fade = smooth(np.linspace(0,1,n))
        pcm[:n] *= fade
        pcm[-n:] *= fade[::-1]
        if samples:
            samples.append(rest)
        samples.append(np.rint(pcm))
    save(args.out/"audio/review/four-crossings.wav", np.concatenate(samples), fs)


if __name__ == "__main__":
    main()
