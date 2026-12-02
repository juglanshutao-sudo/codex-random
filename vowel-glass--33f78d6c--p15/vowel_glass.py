"""Vowel Glass, a score-driven offline formant instrument."""
import argparse
import csv
from dataclasses import dataclass
import math
import os
from pathlib import Path
import tempfile
import wave

import numpy as np
from scipy.signal import lfilter


RATE = 24000
PALETTE = {
    "a": (760, 1230, 2550), "e": (475, 1920, 2620),
    "i": (295, 2270, 2980), "o": (500, 850, 2500),
    "u": (325, 700, 2200), "ae": (665, 1740, 2480),
}
BANDS = ((90, 1.0), (112, 0.84), (154, 0.55))
FIELDS = ("base_hz", "level", "voicing", "vibrato_cents", "f1_hz", "f2_hz", "f3_hz")


@dataclass
class Score:
    title: str
    seed: int
    times: np.ndarray
    controls: np.ndarray


def bounded(token, low, high):
    number = float(token)
    if not math.isfinite(number) or not low <= number <= high:
        raise ValueError(f"{token!r} outside [{low}, {high}]")
    return number


def read_score(path):
    title = None
    seed = None
    palette = PALETTE.copy()
    times, rows = [], []
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = line.partition("#")[0].strip()
        if not line:
            continue
        head, *args = line.split()
        try:
            if head == "title" and args and title is None:
                title = " ".join(args)
            elif head == "seed" and len(args) == 1 and seed is None:
                seed = int(args[0])
                if not 0 <= seed <= 2**32 - 1:
                    raise ValueError("seed must be an unsigned 32-bit integer")
            elif head == "vowel" and len(args) == 4 and not times:
                name, *numbers = args
                freqs = tuple(bounded(n, 160, 6500) for n in numbers)
                if name in palette or not freqs[0] < freqs[1] < freqs[2]:
                    raise ValueError("choose a new vowel name and increasing frequencies")
                palette[name] = freqs
            elif len(args) == 5:
                seconds = bounded(head, 0, 32)
                name, pitch, level, voicing, vibrato = args
                if name not in palette:
                    raise ValueError(f"unknown vowel {name!r}")
                if not times and seconds != 0:
                    raise ValueError("first point must be at 0 seconds")
                if times and seconds - times[-1] < 0.009999999:
                    raise ValueError("points must be at least 0.01 s apart")
                times.append(seconds)
                rows.append((bounded(pitch, 55, 550), bounded(level, 0, 1),
                             bounded(voicing, 0, 1), bounded(vibrato, 0, 85),
                             *palette[name]))
            else:
                raise ValueError("expected title, seed, vowel definition or a six-field point")
        except ValueError as exc:
            raise ValueError(f"{path}:{line_no}: {exc}") from exc
    if title is None or seed is None or len(times) < 2:
        raise ValueError(f"{path}: a title, a seed and at least two points are required")
    return Score(title, seed, np.array(times), np.array(rows))


def interpolate(score, time):
    """Cubic smoothstep at every knot, with pitch in log-frequency space."""
    indexes = np.searchsorted(score.times, time, side="right") - 1
    indexes = np.clip(indexes, 0, len(score.times) - 2)
    start, stop = score.times[indexes], score.times[indexes + 1]
    fraction = np.clip((time - start) / (stop - start), 0, 1)
    blend = (fraction**2 * (3 - 2*fraction))[:, None]
    knots = score.controls.copy()
    knots[:, 0] = np.log2(knots[:, 0])
    result = knots[indexes] + (knots[indexes + 1] - knots[indexes]) * blend
    result[:, 0] = np.exp2(result[:, 0])
    return result


def excited_pitch(time, controls):
    return controls[:, 0] * np.exp2(controls[:, 3] * np.sin(2*np.pi*5.2*time) / 1200)


def resonator(source, frequency, bandwidth):
    # Unrotate the input into the pole's frame, filter, then rotate the output back.
    rotor = np.exp(2j * np.pi * np.cumsum(frequency / RATE))
    radius = np.exp(-np.pi * bandwidth / RATE)
    baseband = lfilter([1-radius], [1, -radius], source * rotor.conj())
    return 2 * (rotor * baseband).real


def synthesize(score):
    count = round(score.times[-1] * RATE)
    time = np.arange(count) / RATE
    c = interpolate(score, time)
    pitch = excited_pitch(time, c)
    phase = 2 * np.pi * np.remainder(np.cumsum(pitch / RATE), 1)
    # A harmonic glottal-like exciter with a tapered band edge below Nyquist.
    pulse = np.zeros(count)
    for harmonic in range(1, math.ceil(7000 / pitch.min())):
        freq = harmonic * pitch
        taper = np.clip((7000 - freq) / 1000, 0, 1)
        pulse += np.cos(harmonic * phase) * taper / harmonic**0.72
    noise = np.random.Generator(np.random.PCG64(score.seed)).uniform(-1, 1, count)
    voicing = c[:, 2]
    source = np.sqrt(voicing) * pulse + 1.9 * np.sqrt(1-voicing) * noise
    signal = np.zeros(count)
    for index, (bandwidth, gain) in enumerate(BANDS):
        signal += gain * resonator(source, c[:, index + 4], bandwidth)
    # Fixed calibration preserves score dynamics, soft saturation bounds full scale.
    edge = np.clip(np.minimum(time, (count-1)/RATE-time) / .006, 0, 1)
    edge = edge**2 * (3-2*edge)
    signal = .94 * np.tanh(1.3 * signal * c[:, 1]) * edge
    return np.rint(signal * 32767).astype("<i2")


def render(score, destination):
    if destination.exists():
        raise ValueError(f"{destination} exists; select a new output directory")
    destination.parent.mkdir(parents=True, exist_ok=True)
    pcm = synthesize(score)
    ticks = np.unique(np.r_[np.arange(math.ceil(score.times[-1] * 100))/100, score.times])
    controls = interpolate(score, ticks)
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        bundle = Path(tmp) / "bundle"
        bundle.mkdir()
        with wave.open(str(bundle / "voice.wav"), "wb") as wav:
            wav.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
            wav.writeframes(pcm.tobytes())
        with (bundle / "trace.csv").open("w", newline="", encoding="utf-8") as trace:
            writer = csv.writer(trace)
            writer.writerow(("seconds", *FIELDS, "exciter_hz"))
            for t, row, hz in zip(ticks, controls, excited_pitch(ticks, controls)):
                writer.writerow([f"{x:.8f}" for x in (t, *row, hz)])
        os.rename(bundle, destination)
    return len(pcm)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("score", type=Path, help="UTF-8 .vgs score")
    parser.add_argument("output", type=Path, help="new directory for voice.wav and trace.csv")
    args = parser.parse_args()
    try:
        score = read_score(args.score)
        frames = render(score, args.output)
    except (ValueError, OSError) as exc:
        parser.exit(2, f"vowel-glass: {exc}\n")
    print(f"{score.title} | {frames / RATE:.3f} s | {frames} frames | {args.output}")


if __name__ == "__main__":
    main()
