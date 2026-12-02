#!/usr/bin/env python3
"""Render an original stereo movement and its sample-addressed score."""
import argparse
import csv
from dataclasses import asdict
import hashlib
import json
import math
from pathlib import Path
import tempfile
import wave

import numpy as np

from clockwork import RATE
from score import events, SCORE


def synth(row):
    length, midi = row["duration_s"], row["midi"]
    kind, brightness = row["instrument"], row["brightness"]
    t = np.arange(round(length * RATE)) / RATE
    hz = 440 * 2 ** ((midi - 69) / 12)
    phase = 2 * np.pi * hz * t
    if kind == "bar":
        # Inharmonic bar modes decay at different rates. A soft fundamental
        # covers the space after the woody strike.
        signal = (np.sin(phase) * np.exp(-t/.20)
                  + .45 * brightness * np.sin(3.92*phase) * np.exp(-t/.053)
                  + .16 * np.sin(8.72*phase) * np.exp(-t/.019))
        attack = .0025
    elif kind == "thumb":
        signal = (np.sin(phase + .15*np.sin(2*phase)*np.exp(-t/.12))
                  + .38*brightness*np.sin(2*phase)*np.exp(-t/.11)
                  + .15*np.sin(3*phase)*np.exp(-t/.09)) * np.exp(-t/.33)
        attack = .005
    elif kind == "wire":
        pluck = .9 * brightness * np.exp(-t/.135) * np.sin(2.01*phase)
        signal = (np.sin(phase + pluck) + .25*np.sin(1.003*phase)) * np.exp(-t/.40)
        attack = .004
    elif kind == "reed":
        vib = .10 * np.sin(2*np.pi*4.5*t) * np.minimum(1, t/.3)
        signal = (np.sin(phase+vib) + .20*brightness*np.sin(3*(phase+vib))
                  + .057*np.sin(5*(phase+vib))) * np.exp(-t/1.8)
        attack = .085
    elif kind == "bow":
        bowed = phase + .08*np.sin(2*np.pi*3.6*t)
        signal = (np.sin(bowed) + .32*brightness*np.sin(2*bowed)
                  + .13*np.sin(3*bowed)) * np.exp(-t/2.8)
        attack = .34
    else:  # glass bell
        signal = (np.sin(phase)*np.exp(-t/.76)
                  + .48*brightness*np.sin(2.70*phase)*np.exp(-t/.35)
                  + .19*np.sin(4.18*phase)*np.exp(-t/.19))
        attack = .009
    release = min(length * .44, .45 if kind in ("reed", "bow") else .16)
    edge = np.sin(np.minimum(1, t/attack)*np.pi/2)**2
    edge *= np.sin(np.minimum(1, (length-t)/release)*np.pi/2)**2
    return row["gain"] * edge * signal


def soundfield(rows, frames):
    """Unmastered linear stereo mix including the original room response."""
    stereo = np.zeros((frames, 2))
    for row in rows:
        mono = synth(row)
        start = row["frame"]
        sample = mono[:frames-start]
        angle = (row["pan"] + 1) * np.pi / 4
        stereo[start:start+len(sample), 0] += sample * math.cos(angle)
        stereo[start:start+len(sample), 1] += sample * math.sin(angle)
    # Low-level early reflections, from the dry mix, preserve attack definition.
    reflected = stereo.copy()
    for delay, amount in ((.031, .075), (.053, .047), (.079, .031)):
        offset = round(delay * RATE)
        reflected[offset:] += amount * stereo[:-offset, ::-1]
    return reflected


def quantize(field, gain):
    return np.rint(field * (32767 * gain)).astype("<i2")


def mix(rows, seconds, tail):
    field = soundfield(rows, round(RATE * (seconds + tail)))
    gain = float(.84 / np.max(np.abs(field)))
    return quantize(field, gain), gain


def render(slug, seed, seconds, out):
    m = SCORE[slug]
    if out.exists():
        raise ValueError(f"output exists: {out} (choose a new directory)")
    out.parent.mkdir(parents=True, exist_ok=True)
    rows = events(slug, seed, seconds)
    pcm, gain = mix(rows, seconds, m.tail)
    # Publish all take files together, on this filesystem.
    with tempfile.TemporaryDirectory(prefix=".cadence-", dir=out.parent) as temp:
        album = Path(temp) / "take"
        album.mkdir()
        with wave.open(str(album / "audio.wav"), "wb") as w:
            w.setparams((2, 2, RATE, 0, "NONE", "not compressed"))
            w.writeframes(pcm.tobytes())
        with (album / "beats.csv").open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
        info = dict(version=2, movement=slug, title=m.title, seed=seed, beats=m.beats,
                    clock_seconds=seconds, tail_seconds=m.tail, sample_rate=RATE, frames=len(pcm),
                    attacks=len(rows), master_gain=gain, parts=[asdict(p) for p in m.parts],
                    pcm_sha256=hashlib.sha256(pcm.tobytes()).hexdigest())
        (album / "score.json").write_text(json.dumps(info, indent=2, ensure_ascii=False) + "\n")
        fingerprints = {name: hashlib.sha256((album / name).read_bytes()).hexdigest()
                        for name in ("audio.wav", "beats.csv", "score.json")}
        receipt = {"format": "cadence-take/1", "sha256": fingerprints}
        (album / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
        album.rename(out)
    return info


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("list", help="show movements and score durations")
    run = sub.add_parser("render", help="write a stereo WAV, beat CSV and score manifest")
    run.add_argument("movement", choices=SCORE)
    run.add_argument("--seed", type=int, default=17, help="integer 0 to 4294967295 (default 17)")
    run.add_argument("--seconds", type=float, help="time to final downbeat, 12–60 (default from score)")
    run.add_argument("--out", type=Path, required=True, help="new take directory")
    args = parser.parse_args()
    if args.action == "list":
        for slug, m in SCORE.items():
            print(f"{slug:10} {m.title:18} {m.seconds:g}s + {m.tail:g}s release")
        return
    seconds = args.seconds if args.seconds is not None else SCORE[args.movement].seconds
    if not 0 <= args.seed < 2**32:
        parser.error("--seed must be in [0, 4294967295]")
    if not 12 <= seconds <= 60:
        parser.error("--seconds must be finite and in [12, 60]")
    try:
        result = render(args.movement, args.seed, seconds, args.out)
    except (OSError, ValueError) as e:
        parser.exit(1, f"cadence: {e}\n")
    print(f'{result["title"]} · {result["attacks"]} attacks · {result["frames"] / RATE:.2f}s\n{args.out}/audio.wav')


if __name__ == "__main__":
    main()
