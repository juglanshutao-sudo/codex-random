#!/usr/bin/env python3
"""A deterministic, score-driven Karplus–Strong string ensemble."""
import argparse
import csv
import hashlib
import json
import math
import random
import re
import sys
import tempfile
import wave
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

RATE = 22050
PITCH = re.compile(r"([A-G])([#b]?)([2-7])")
SEMITONES = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)


@dataclass(frozen=True)
class Voice:
    pick: float
    damping: float
    decay: float
    pan: float
    level: float
    pickup: float | None = None


@dataclass
class Chapter:
    name: str
    first: int
    bars: int = 0


@dataclass
class Score:
    title: str = ""
    tempo: float = 108
    seed: int = 7
    voices: dict = field(default_factory=dict)
    chapters: list = field(default_factory=list)
    events: list = field(default_factory=list)
    bars: int = 0


def pitch_number(token):
    match = PITCH.fullmatch(token)
    if not match:
        raise ValueError(f"invalid pitch {token!r}")
    note, accidental, octave = match.groups()
    midi = 12 * (int(octave) + 1) + SEMITONES[note] + {"": 0, "#": 1, "b": -1}[accidental]
    if not 36 <= midi <= 96:
        raise ValueError("pitch outside C2..C7")
    return midi


def bounded(token, low, high, label):
    value = float(token)
    if not low <= value <= high:
        raise ValueError(f"{label} must be {low}..{high}")
    return value


def parse(source):
    score = Score()
    declared = set()
    used_rows = set()
    for line_no, raw in enumerate(source.splitlines(), 1):
        line = raw.partition("//")[0].strip()
        if not line:
            continue
        key, *args = line.split()
        try:
            if key in {"title", "tempo", "seed", "voice"} and score.chapters:
                raise ValueError("headers belong before first chapter")
            if key in {"title", "tempo", "seed"}:
                if key in declared or not args:
                    raise ValueError(f"duplicate or empty {key}")
                declared.add(key)
                if key == "title":
                    score.title = " ".join(args)
                elif len(args) != 1:
                    raise ValueError(f"{key} expects one value")
                elif key == "tempo":
                    score.tempo = bounded(args[0], 35, 240, "tempo")
                else:
                    score.seed = int(args[0])
            elif key == "voice":
                if len(args) not in (6, 7):
                    raise ValueError("voice NAME PICK DAMP T60 PAN LEVEL [PICKUP]")
                name, *settings = args
                if not re.fullmatch(r"[a-z][a-z0-9_-]{0,23}", name) or name in score.voices:
                    raise ValueError("invalid or duplicate voice name")
                bounds = [(.03, .97, "pick"), (0, 1, "damp"), (.1, 6, "T60"),
                          (-1, 1, "pan"), (.01, 1, "level")]
                if len(settings) == 6:
                    bounds.append((.03, .97, "pickup"))
                score.voices[name] = Voice(*(bounded(s, *b) for s, b in zip(settings, bounds)))
            elif key == "@":
                if not args or (score.chapters and score.chapters[-1].bars == 0):
                    raise ValueError("chapter needs a name and at least one bar")
                score.chapters.append(Chapter(" ".join(args), score.bars))
            elif line == "|":
                if not score.chapters or score.bars >= 256:
                    raise ValueError("each bar needs a chapter, maximum 256 bars")
                score.chapters[-1].bars += 1
                score.bars += 1
                used_rows.clear()
            elif key.endswith(":"):
                name = key[:-1]
                if not score.chapters or not score.chapters[-1].bars:
                    raise ValueError("row needs an open bar")
                if name not in score.voices or name in used_rows or len(args) != 8:
                    raise ValueError("row requires one declared voice per bar and eight cells")
                used_rows.add(name)
                for step, cell in enumerate(args):
                    if cell == ".":
                        continue
                    shades = {"!": 1., "?": .38}
                    strength = shades.get(cell[-1], .72)
                    pitches = (cell[:-1] if cell[-1] in shades else cell).split("+")
                    if len(pitches) > 6:
                        raise ValueError("maximum six pitches per chord")
                    notes = [pitch_number(p) for p in pitches]
                    if len(set(notes)) != len(notes):
                        raise ValueError("doubled pitch in chord")
                    score.events.extend(((score.bars - 1) * 8 + step, name, n, strength)
                                        for n in notes)
            else:
                raise ValueError(f"unknown instruction {key!r}")
        except ValueError as exc:
            raise ValueError(f"line {line_no}: {exc}") from None
    if not (score.title and score.events and score.chapters and score.chapters[-1].bars):
        raise ValueError("score needs a title, at least one note and a bar in every chapter")
    return score


def pluck(midi, voice, strength, seed):
    hz = 440 * 2 ** ((midi - 69) / 12)
    period = RATE / hz
    damping = .5 * voice.damping
    omega = 2 * math.pi / period
    filter_delay = math.atan2(damping * math.sin(omega),
                              1 - damping + damping * math.cos(omega)) / omega
    # A 0.5..1.5 sample allpass stays away from marginal coefficients.
    delay = int(period - filter_delay - .5)
    frac = period - filter_delay - delay
    ratio = math.tan(frac * omega / 2) / math.tan(omega / 2)
    allpass = (1 - ratio) / (1 + ratio)
    feedback = 10 ** (-3 / (hz * voice.decay))
    count = round(voice.decay * RATE)
    size = delay + 2
    rng = random.Random(seed)
    noise = [rng.uniform(-1, 1) for _ in range(size)]
    offset = max(1, round(voice.pick * size))
    history = []
    for i in range(size):
        phase = i / size
        triangle = phase / voice.pick if phase < voice.pick else (1 - phase) / (1 - voice.pick)
        strike = noise[i] - noise[(i - offset) % size]
        history.append((triangle - .5) * 1.45 + .19 * strike)
    mean = sum(history) / size
    x = [v - mean for v in history] + [0.] * count
    prev_filtered = (1 - damping) * x[size-delay-1] + damping * x[size-delay-2]
    prev_delayed = x[-1]
    out = np.empty(count)
    # Excitation and fractional phase need not join at identical levels. Remove
    # the resulting DC mode at the pickup, outside the tuned feedback loop.
    pole = math.exp(-2 * math.pi * 18 / RATE)
    prev_pickup = 0.
    for i in range(size, len(x)):
        j = i - delay
        filtered = (1 - damping) * x[j] + damping * x[j-1]
        delayed = allpass * (filtered - prev_delayed) + prev_filtered
        x[i] = delayed * feedback
        prev_pickup = x[i] - x[i-1] + pole * prev_pickup
        out[i-size] = prev_pickup
        prev_delayed, prev_filtered = delayed, filtered
    if voice.pickup is not None:
        # The outgoing and reflected waves pass the selected point at
        # different times. Their difference cancels modes with a node there.
        lag = period * voice.pickup
        shifted = np.interp(np.arange(count) - lag, np.arange(count), out, left=0.)
        out = .5 * (out - shifted)
    signal = out * (voice.level * strength)
    attack, release = round(.0015 * RATE), round(.012 * RATE)
    signal[:attack] *= np.linspace(0, 1, attack)
    signal[-release:] *= np.linspace(1, 0, release)
    return signal


def tick_frame(tick, tempo):
    return round(RATE * tick * 30 / tempo)


def mix(score):
    events = sorted(score.events)
    end = max(tick_frame(t, score.tempo) + round(score.voices[v].decay * RATE)
              for t, v, _, _ in events)
    frames = max(end, tick_frame(score.bars * 8, score.tempo))
    stereo = np.zeros((frames, 2))
    for tick, name, note, strength in events:
        # Stable across process runs and independent of the order of the score rows.
        seed = hashlib.sha256(f"{score.seed}/{tick}/{name}/{note}".encode()).digest()
        voice = score.voices[name]
        signal = pluck(note, voice, strength, seed)
        start = tick_frame(tick, score.tempo)
        angle = (voice.pan + 1) * math.pi / 4
        stereo[start:start + len(signal)] += signal[:, None] * [math.cos(angle), math.sin(angle)]
    peak = float(np.max(np.abs(stereo)))
    gain = min(1., .92 / max(peak, 1e-12))
    return np.rint(stereo * (32767 * gain)).astype("<i2"), gain


def write_wav(path, samples):
    with wave.open(str(path), "wb") as stream:
        stream.setparams((2, 2, RATE, 0, "NONE", "not compressed"))
        stream.writeframes(samples.tobytes())


def render(score, destination):
    if destination.exists():
        raise ValueError(f"output already exists: {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    pcm, gain = mix(score)
    with tempfile.TemporaryDirectory(dir=destination.parent) as temporary:
        bundle = Path(temporary) / "take"
        bundle.mkdir()
        write_wav(bundle / "master.wav", pcm)
        chapters = []
        for i, chapter in enumerate(score.chapters):
            start = tick_frame(chapter.first * 8, score.tempo)
            stop = (tick_frame(score.chapters[i+1].first * 8, score.tempo)
                    if i+1 < len(score.chapters) else len(pcm))
            name = f"{i+1:02d}.wav"
            write_wav(bundle / name, pcm[start:stop])
            chapters.append(dict(name=chapter.name, file=name, first_frame=start, stop_frame=stop))
        report = dict(title=score.title, sample_rate=RATE, frames=len(pcm), notes=len(score.events),
                      octaves="C2..C7", mix_gain=gain,
                      peak_pcm=int(np.abs(pcm).max()), chapters=chapters)
        (bundle / "take.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
        with (bundle / "envelope.csv").open("w", newline="") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(("first_frame", "rms_left", "rms_right"))
            for i in range(0, len(pcm), RATE//10):
                block = pcm[i:i+RATE//10].astype(float) / 32768
                writer.writerow([i, *(f"{v:.7f}" for v in np.sqrt(np.mean(block**2, axis=0)))])
        bundle.rename(destination)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    for mode in ("check", "render"):
        sub = modes.add_parser(mode)
        sub.add_argument("score", type=Path)
        if mode == "render":
            sub.add_argument("-o", "--out", type=Path, required=True, help="new take directory")
    args = parser.parse_args()
    try:
        score = parse(args.score.read_text(encoding="utf8"))
        if args.mode == "render":
            result = render(score, args.out)
            print(f"{args.out}/master.wav  {result['frames']/RATE:.3f}s  peak {result['peak_pcm']}")
        else:
            print(f"{score.title} | {score.bars} bars | {len(score.events)} notes | {len(score.chapters)} chapters")
    except (ValueError, OSError) as exc:
        parser.exit(2, f"comb-score: {exc}\n")


if __name__ == "__main__":
    main()
