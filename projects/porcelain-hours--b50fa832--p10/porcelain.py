#!/usr/bin/env python3
"""Porcelain Hours: compose a performance, or render the paper score to PCM."""
import argparse
import csv
from functools import lru_cache
import math
from pathlib import Path
import wave
import numpy as np
from scipy.signal import resample_poly

from outputs import require_distinct, staged
from score import BOWLS, DURATION, compose, read_score, write_score

# In each tuple: five mode ratios, relative amplitudes, fundamental T60,
# overtone decay multiplier, stereo seat (-1..1), split-mode beating in cents.
VOICES = {
    "Moon": ((1, 1.011, 2.71, 4.31, 6.08), (1,.19,.33,.13,.055), 4.2,.67,-.24,2.8),
    "Foot": ((1, 1.49, 2.16, 3.47, 5.11), (1,.21,.33,.15,.065), 3.8,.73,-.09,1.4),
    "Celadon": ((1, 1.997, 2.89, 4.90, 7.4), (.82,.35,.28,.08,.04), 3.3,.60,.34,4.7),
    "Lip": ((1, 2.43, 3.91, 5.19, 7.84), (.58,.44,.32,.21,.09), 1.72,.66,-.66,5.2),
    "Cobalt": ((1, 1.503, 2.08, 3.73, 5.67), (.98,.29,.22,.16,.12), 5.5,.71,.08,2.2),
    "Crackle": ((1, 1.72, 3.29, 5.58, 8.21), (.54,.45,.27,.17,.12), 1.35,.59,.75,7.6),
}
# Ratios of early reflections measured in seconds, with cross-channel return.
REFLECTIONS = ((.023,.12), (.047,.10), (.081,.075), (.137,.058), (.223,.040),
               (.349,.030), (.491,.016), (.681,.008), (.907,.004))
TOUCH = {"felt": (.0060,.65,1), "knuckle": (.0014,1.08,.66),
         "rim": (.0021,1.28,.87), "edge": (.0009,1.56,.54),
         "held": (.0080,.63,1.64)}


def ring_time(bowl, touch):
    return 1.55 * VOICES[bowl][2] * TOUCH[touch][2]


@lru_cache(maxsize=32)
def ceramic(bowl, midi, touch, rate):
    ratios, amplitudes, t60, decay, _, split = VOICES[bowl]
    attack, brightness, sustain = TOUCH[touch]
    f = 440 * 2**((midi-69)/12)
    time = np.arange(math.ceil(rate * ring_time(bowl, touch))) / rate
    out = np.zeros_like(time)
    for k, (ratio, amp) in enumerate(zip(ratios, amplitudes)):
        freq = f * ratio
        if freq * (2**(split/1200)) >= .46*rate:
            continue
        # An impact jumps a few cents sharp and relaxes during its first 35 ms.
        phase = (2*math.pi*freq)*(time + .00018*(-np.expm1(-time/.035)))
        mode = np.sin(phase)
        if k == 0:
            mode = .78*mode + .22*np.sin(phase*2**(split/1200))
        # The material's higher modes settle before the pitched core.
        tail = t60 * sustain * decay**k
        out += amp * brightness**min(2, k) * mode * np.exp(-6.907755*time/tail)
    out *= -np.expm1(-time/attack)
    # A short deterministic body contact gives hard strokes an audible consonant.
    tap = min(len(time), round(.027*rate))
    tick = time[:tap]
    contact = np.sin(2*math.pi*min(.35*rate, f*3.18)*tick)
    out[:tap] += .14*brightness*contact*np.exp(-tick/.003)*(-np.expm1(-tick/.0006))
    return out.astype(np.float32)


def true_peak(mix):
    """Four times oversampled amplitude; overlap supplies the FIR at block edges."""
    peak = 0.
    for start in range(0, len(mix), 65536):
        end = min(len(mix), start+65536)
        left = max(start-32, 0)
        subsamples = resample_poly(mix[left:end+32], 4, 1, axis=0)
        core = subsamples[4*(start-left):4*(end-left)]
        peak = max(peak, float(np.max(np.abs(core))))
    return peak


def render(events, rate, solo=None):
    events = [e for e in events if solo is None or e.bowl == solo]
    if not events:
        raise ValueError("the requested bowl has no part in this score")
    duration = max(DURATION, max(e.sec + ring_time(e.bowl, e.touch) +
                   REFLECTIONS[-1][0] + .1 for e in events))
    dry = np.zeros((math.ceil(duration*rate), 2), dtype=np.float32)
    for event in events:
        tone = ceramic(event.bowl, event.midi, event.touch, rate)
        start = round(event.sec*rate)
        angle = (VOICES[event.bowl][4]+1)*math.pi/4
        for channel, seat in enumerate((math.cos(angle), math.sin(angle))):
            dry[start:start+len(tone),channel] += tone*(seat*event.strength)
    wet = np.zeros_like(dry)
    for i, (seconds, gain) in enumerate(REFLECTIONS):
        delay = round(seconds*rate)
        source = dry[:, ::-1] if i%3 != 1 else dry
        wet[delay:] += gain*source[:-delay]
    dry += wet
    peak = true_peak(dry)
    if peak <= 0:
        raise ValueError("no audible samples")
    dry *= 10**(-1.8/20)/peak
    return dry


def save_wav(path, mix, rate):
    with staged(path) as temporary, wave.open(str(temporary), "wb") as file:
        file.setparams((2, 3, rate, 0, "NONE", "not compressed"))
        for start in range(0, len(mix), 65536):
            pcm = np.rint(mix[start:start+65536]*(2**23-1)).astype("<i4")
            packed = pcm.view(np.uint8).reshape(-1, 4)[:, :3].tobytes()
            file.writeframesraw(packed)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    score = commands.add_parser("score", help="write the score of a seed as editable CSV")
    score.add_argument("out", type=Path)
    score.add_argument("--seed", type=int, default=811)
    record = commands.add_parser("render", help="record an edition or an edited score")
    record.add_argument("out", type=Path)
    source = record.add_mutually_exclusive_group()
    source.add_argument("--seed", type=int, default=811)
    source.add_argument("--score", type=Path)
    record.add_argument("--rate", type=int, choices=(24000, 44100, 48000), default=48000)
    record.add_argument("--solo", choices=BOWLS)
    args = cli.parse_args()
    try:
        if args.command == "score":
            events = compose(args.seed)
            write_score(args.out, events)
            print(f"{len(events)} strikes → {args.out}")
        else:
            if args.score:
                require_distinct(args.score, args.out)
            events = read_score(args.score) if args.score else compose(args.seed)
            mix = render(events, args.rate, args.solo)
            save_wav(args.out, mix, args.rate)
            print(f"{len(mix)/args.rate:.3f} s, {args.rate} Hz, PCM24 stereo → {args.out}")
    except (OSError, ValueError, csv.Error) as error:
        cli.exit(2, f"porcelain: {error}\n")


if __name__ == "__main__":
    main()
