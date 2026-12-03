"""Audition one instrument strike at two points of a movement's walking route."""
import argparse
import json
import math
import os
from pathlib import Path
import tempfile
import wave

import numpy as np

from render import actors, impact, load_scores, posts
from scatter import RATE, arrivals, deposit


def strike_at(piece, strike, when):
    _, voice, strength = piece["hits"][strike - 1]
    hit = impact(voice, strike - 1) * strength
    source, ears = actors(piece, when)
    row = posts(piece)
    paths = [arrivals(source, ear, row) for ear in ears]
    end = max(t for direct, echoes in paths for t, _ in [direct, *echoes])
    if end > 10:
        raise ValueError("audition supports propagation delays up to ten seconds")
    length = math.ceil(end * RATE) + len(hit) + 2
    mix = np.zeros((length, 2))
    echoes_only = np.zeros_like(mix)
    times = []
    for side, (direct, echoes) in enumerate(paths):
        for delay, gain in echoes:
            deposit(echoes_only[:, side], hit, delay * RATE, gain * (.12 if voice == "heel" else .50))
        deposit(mix[:, side], hit, direct[0] * RATE, direct[1])
        times.append(dict(direct_ms=1000 * direct[0],
                          first_return_ms=1000 * min(t for t, _ in echoes),
                          last_return_ms=1000 * max(t for t, _ in echoes)))
    return (mix + echoes_only, echoes_only), times


def export_pair(piece, strike, other, target):
    if not 1 <= strike <= len(piece["hits"]):
        raise ValueError("strike is a one-based score index")
    if not math.isfinite(other) or not 0 <= other <= piece["duration"]:
        raise ValueError("comparison time must lie on the walking route")
    if os.path.lexists(target):
        raise ValueError("choose a new output directory")
    start, voice, _ = piece["hits"][strike - 1]
    at_a, paths_a = strike_at(piece, strike, start)
    at_b, paths_b = strike_at(piece, strike, other)
    signals = [at_a[0], at_b[0], at_a[1], at_b[1]]
    period = max(RATE, max(len(s) for s in signals) + RATE // 3)
    gain = .83 * 32767 / max(np.max(np.abs(s)) for s in signals)
    sequence = np.zeros((period * 4, 2), dtype="<i2")
    labels = []
    for i, (s, scene) in enumerate(zip(signals, ("A full", "B full", "A returns", "B returns"))):
        sequence[i*period:i*period+len(s)] = np.rint(s * gain).astype("<i2")
        labels.append({"sample": i*period, "seconds": i*period/RATE, "segment": scene})
    report = dict(movement=piece["title"], strike=strike, voice=voice, sample_rate_hz=RATE,
                  times_on_route_s=[start, other], arrivals_ms_by_ear=dict(A=paths_a, B=paths_b),
                  segments=labels)
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        folder = Path(tmp) / "pair"
        folder.mkdir()
        with wave.open(str(folder / "pair.wav"), "wb") as out:
            out.setparams((2, 2, RATE, 0, "NONE", "not compressed"))
            out.writeframes(sequence.tobytes())
        (folder / "timing.json").write_text(json.dumps(report, indent=2) + "\n")
        if os.path.lexists(target):
            raise ValueError("output appeared during render")
        folder.rename(target)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("score", type=Path)
    parser.add_argument("strike", type=int, help="one-based strike in the score")
    parser.add_argument("other", type=float, help="comparison position in seconds on the same route")
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    try:
        if not args.score.is_file():
            raise ValueError("choose one score file")
        result = export_pair(load_scores(args.score)[0], args.strike, args.other, args.out)
    except (OSError, ValueError, OverflowError) as exc:
        parser.exit(2, f"audition: {exc}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
