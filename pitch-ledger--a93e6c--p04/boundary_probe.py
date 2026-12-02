"""Reproduce the method reviewer's phase sweep on user-loadable int16 PCM."""
import argparse
from pathlib import Path

import numpy as np

from estimators import estimate, FRAME
from signals import central, RATE, save_wav
from study import classify, rounded, write_csv


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    start = (RATE - FRAME) // 2
    t = (np.arange(RATE) - start) / RATE
    for hz in (60, 60.01, 61, 996, 998, 999, 999.99, 1000):
        for phase_index in range(16):
            phase = 2 * np.pi * phase_index / 16
            signal = 0.8 * np.sin(2 * np.pi * hz * t + phase)
            fade = np.linspace(0, 1, 320)
            signal[:320] *= fade
            signal[-320:] *= fade[::-1]
            pcm = np.rint(32767 * signal).astype("<i2")
            if phase_index == 0 and hz in (60, 999, 1000):
                save_wav(out / f"edge-{hz}hz.wav", pcm)
            for method, reading in estimate(central(pcm, FRAME), RATE).items():
                outcome, cents = classify(hz, reading.hz)
                rows.append(dict(hz=hz, phase_index=phase_index, method=method,
                                 estimate_hz=rounded(reading.hz), decision=reading.decision,
                                 outcome=outcome, signed_cents=rounded(cents)))
    write_csv(out / "boundary.csv", rows)
    print(f"{len(rows)} measurements in {out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("out/edges"))
    run(parser.parse_args().out)
