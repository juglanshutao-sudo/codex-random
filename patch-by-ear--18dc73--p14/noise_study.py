"""Measure selective prediction under paired additive noise on unseen synthetic presets."""
import argparse
import csv
from pathlib import Path
import sys

import numpy as np

from instrument import HIGH, KEYS, LOW, render, samples
from matcher import infer

ROOT = Path(__file__).resolve().parent
LEVELS = (None, 60, 40, 30, 20, 10)


def sweep(seed, count):
    generator = np.random.default_rng(seed)
    with np.load(ROOT / "model.npz", allow_pickle=False) as model:
        for preset_id in range(count):
            params = generator.uniform(LOW, HIGH)
            note = int(generator.integers(48, 73))
            clean = render(params, note, gain=0.55, phase=generator.uniform(0, 2*np.pi))
            noise = generator.normal(size=clean.shape)
            noise *= np.linalg.norm(clean) / np.linalg.norm(noise)
            for snr in LEVELS:
                signal = clean if snr is None else clean + noise * 10**(-snr/20)
                pcm = samples(signal).astype(float) / 32767
                prediction, _ = infer(model, pcm)
                row = dict(seed=seed, preset=preset_id, midi=note, snr_db="clean" if snr is None else snr,
                           status=prediction["status"], reason=" | ".join(prediction["reasons"]))
                for key, value in zip(KEYS, params):
                    row[key] = value
                    row["error_" + key] = (abs(prediction["preset"][key] - value)
                                           if prediction["status"] == "matched" else "")
                yield row


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=18373014)
    parser.add_argument("--count", type=int, default=48)
    args = parser.parse_args()
    if args.count <= 0:
        parser.error("--count must be positive")
    rows = iter(sweep(args.seed, args.count))
    first = next(rows)
    writer = csv.DictWriter(sys.stdout, fieldnames=list(first), lineterminator="\n")
    writer.writeheader()
    writer.writerow(first)
    writer.writerows(rows)
