"""Reproduce the interoperability measurements with an independently built LiquidSFZ."""
import argparse
import csv
from pathlib import Path
import subprocess
import tempfile
import wave

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RATE = 24000


def candidate_score(rendered, filename, semitones):
    with wave.open(str(ROOT / "example/samples" / filename)) as f:
        original = np.frombuffer(f.readframes(f.getnframes()), dtype="<i2").astype(float)
    # Compare the same 0.35-second interior segment, allowing small host latency.
    pos = np.arange(2400, 10800)
    reference = np.interp(pos * 2**(semitones/12), np.arange(len(original)), original)
    reference -= reference.mean()
    def score(lag):
        x = rendered[pos+lag].astype(float)
        x -= x.mean()
        return np.dot(reference, x) / (np.linalg.norm(reference) * np.linalg.norm(x))
    return max(score(lag) for lag in range(-48, 49))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("executable", type=Path, help="compiled host_probe")
    parser.add_argument("csv", type=Path)
    a = parser.parse_args()
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        raw = Path(tmp)/"out.f32"
        for key, velocity, source, other, shift in (
            (72, 70, "Soft-C4.wav", "Normal-C4.wav", 0),
            (75, 71, "Normal-C4.wav", "Soft-C4.wav", 3),
            (76, 70, "Soft-G4.wav", "Normal-G4.wav", -3),
            (79, 71, "Normal-G4.wav", "Soft-G4.wav", 0),
            (68, 80, "", "", 0),
        ):
            subprocess.run([a.executable.resolve(), ROOT/"example/instrument/instrument.sfz",
                            str(key), str(velocity), raw], check=True)
            data = np.fromfile(raw, dtype=np.float32)
            rms = float(np.sqrt(np.mean(data**2)))
            good = candidate_score(data, source, shift) if source else None
            alternate = candidate_score(data, other, shift) if source else None
            if source and (rms <= 0 or good < 0.90 or good <= alternate):
                raise ValueError((key, velocity, rms, good, alternate))
            if not source and rms != 0:
                raise ValueError(("outside mapped range", rms))
            rows.append(dict(key=key, velocity=velocity, expected=source, semitones=shift,
                             host_rms=rms, expected_correlation=good, other_layer_correlation=alternate))
    with a.csv.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
