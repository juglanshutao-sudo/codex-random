"""Measure two complete, frame-aligned practice editions with NumPy and wave."""
import argparse
import csv
import json
from pathlib import Path
import wave

import numpy as np


def samples(path):
    with wave.open(str(path)) as w:
        if (w.getframerate(), w.getnchannels(), w.getsampwidth()) != (44100, 2, 2):
            raise ValueError(f"unsupported PCM format: {path}")
        return np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").reshape(-1, 2).astype(np.int32)


def compare(folder):
    info = json.loads((folder / "edition.json").read_text())
    a, b = (samples(folder / f"{name}.wav") for name in ("phase", "straight"))
    reunion = info["reunion_frame"]
    delta = a-b
    if len(a) != info["frames"] or a.shape != b.shape:
        raise ValueError("edition lengths differ")
    stem_sum = np.zeros_like(a)
    for name in info["files"]:
        if name.startswith("stems/"):
            stem_sum += samples(folder/name)
    with (folder / "cues.csv").open() as f:
        cues = list(csv.DictReader(f))
    midpoint = max(int(r["beat"]) for r in cues) // 2
    landmarks = [dict(part=r["part"], original=int(r["phase_frame"]), straight=int(r["straight_frame"]))
                 for r in cues if int(r["beat"]) == midpoint]
    windows = {"opening": (0, 4410), "middle": (reunion//2-22050, reunion//2+22050),
               "release": (reunion+39690, reunion+46305)}
    metrics = {}
    for name, (start, end) in windows.items():
        difference = delta[start:end]
        metrics[name] = dict(frames=[start, end],
                             difference_rms_lsb=round(float(np.sqrt(np.mean(difference.astype(float)**2))),3),
                             signal_rms_lsb=round(float(np.sqrt(np.mean(a[start:end].astype(float)**2))),3))
    max_error = int(np.abs(a-stem_sum).max())
    if max_error > 2 or metrics["opening"]["difference_rms_lsb"] > 0 or metrics["release"]["difference_rms_lsb"] > 1:
        raise ValueError("common-gain or time-alignment check failed")
    if metrics["middle"]["difference_rms_lsb"] < 500 or metrics["release"]["signal_rms_lsb"] < 3:
        raise ValueError("contrast or final resonance too quiet for this check")
    return dict(movement=info["movement"], frames=len(a), reunion_frame=reunion, middle_beat=midpoint,
                middle_cues=landmarks, max_stem_sum_error_lsb=max_error, windows=metrics)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("editions", nargs="+", type=Path)
    args = p.parse_args()
    print(json.dumps([compare(e) for e in args.editions], indent=2))
