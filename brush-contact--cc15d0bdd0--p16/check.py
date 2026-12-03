"""Measured tests of motion, tonal balance and file round-trip. Run from this directory."""
import copy
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import welch

from brush import RATE, read_score, render, validate


def spectrum(x):
    mono = np.asarray(x, dtype=float).mean(axis=1) / 32768
    freq, power = welch(mono, RATE, nperseg=1024)
    return {"rms": round(float(np.sqrt(np.mean(mono**2))), 5),
            "centroid_hz": round(float(freq @ power / power.sum()), 1) if power.sum() else None}


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def tests(tmp):
    base = {"format":"brush-contact/1", "title":"Probe", "bpm":60, "beats":1,
            "seed":831, "material":"chalk", "strokes":[]}
    results = {}

    def probe(label, points, material="chalk"):
        score = dict(base, material=material, strokes=[{"id":"test", "hand":"L", "at":0, "points":points}])
        path = tmp / label
        render(score, path)
        _, signal = wavfile.read(path / "performance.wav")
        results[label] = spectrum(signal[RATE//5:4*RATE//5])
        return signal

    out = [[0,-0.6,0,0.65],[1,0.6,0,0.65]]
    probe("outbound", out)
    probe("return", [[0,0.6,0,0.65],[1,-0.6,0,0.65]])
    probe("light", [[0,-0.6,0,0.16],[1,0.6,0,0.16]])
    probe("slow", [[0,-0.12,0,0.65],[1,0.12,0,0.65]])
    probe("vellum", out, "vellum")
    still = probe("stationary", [[0,-0.6,0,0.9],[1,-0.6,0,0.9]])
    lift = probe("moving_lift", [[0,-0.8,0,0.8],[0.3,-0.4,0,0],[0.7,0.4,0,0],[1,0.8,0,0.7]])
    assert not np.any(still) and not np.any(lift[round(0.3*RATE):round(0.7*RATE)+1])
    results["moving_lift"]["air_interval_nonzero"] = int(np.count_nonzero(lift[7200:16801]))
    metric = results["outbound"]
    assert metric["centroid_hz"] > results["return"]["centroid_hz"] + 500
    assert metric["centroid_hz"] > results["light"]["centroid_hz"] + 200
    assert metric["centroid_hz"] > results["vellum"]["centroid_hz"] + 400
    assert metric["rms"] > 1.8 * results["slow"]["rms"]
    assert metric["rms"] > 2 * results["light"]["rms"]

    score = read_score(Path("scores/tide-table.json"))
    a, b, c = (tmp / p for p in ("first", "replay", "new-seed"))
    render(score, a)
    render(read_score(a), b)
    other = copy.deepcopy(score)
    other["seed"] += 1
    render(other, c)
    files = ("score.json","performance.wav","trajectory.csv")
    assert all(digest(a / f) == digest(b / f) for f in files)
    assert digest(a / files[1]) != digest(c / files[1])
    assert digest(a / files[2]) == digest(c / files[2])
    rate, x = wavfile.read(a / files[1])
    assert x.shape == (320000, 2) and rate == RATE
    # In the piece the left hand travels in air and the right is resting, beats 12.82–13.68.
    gap = x[int(12.83*RATE*60/108):int(13.67*RATE*60/108)]
    assert not np.any(gap)
    score["strokes"][1]["points"][1][0] = 0
    try:
        validate(score)
    except ValueError as error:
        results["invalid_score"] = str(error)
    else:
        raise AssertionError("non-increasing beat accepted")
    previous = digest(a / files[1])
    conflict = subprocess.run([sys.executable, "brush.py", str(b), "--out", str(a)], capture_output=True, text=True)
    assert conflict.returncode == 2 and digest(a / files[1]) == previous
    results["piece"] = {**spectrum(x), "frames":len(x), "peak_pcm":int(np.max(abs(x))),
                        "in_air_nonzero":int(np.count_nonzero(gap)), "wav_sha256":previous,
                        "repeat_all_three":True,"new_seed_same_trace":True}
    return results


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        print(json.dumps(tests(Path(folder)), indent=2, ensure_ascii=False))
