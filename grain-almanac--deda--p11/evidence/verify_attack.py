"""Verify encoded attack-study PCM against an independent analytical envelope."""
import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import wave

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
ALBUM = ROOT / "album"


def load(path):
    with wave.open(str(path), "rb") as f:
        return np.frombuffer(f.readframes(f.getnframes()), "<i2").reshape(-1, f.getnchannels())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    score = json.loads((ROOT / "score.json").read_text())
    sr = score["sample_rate"]
    n = round(sr * .30)
    src = load(ALBUM / "source.wav")[:, 0].astype(float)
    start = round(.09 * sr)
    original = src[start:start+n]
    pcm = load(ALBUM / "attack-study.wav")
    assert len(pcm) == 3 * sr and np.array_equal(pcm[:, 0], pcm[:, 1])
    predicted = []
    centers = []
    for i, attack in enumerate((.15, .50, .85)):
        peak = round((n - 1) * attack) if attack != .5 else (n - 1) / 2
        indices = np.arange(n)
        phase = np.where(indices <= peak, indices / peak, (n-1-indices) / (n-1-peak))
        env = np.sin(phase * np.pi / 2)**2
        model = np.zeros(sr)
        for t in (.07, .56):
            onset = round(t * sr)
            model[onset:onset+n] = original * env
        predicted.append(model)
        onset = i * sr + round(.07 * sr)
        power = pcm[onset:onset+n, 0].astype(float)**2
        center = np.dot(indices, power) / power.sum() / sr
        centers.append(center)
        print(f"cell {i+1}: attack={attack:.2f}, envelope peak={peak/sr*1000:.2f}ms, PCM energy centroid={center*1000:.2f}ms")
    model = np.concatenate(predicted)
    model *= 27852 / np.max(np.abs(model))
    error = np.max(np.abs(pcm[:, 0] - np.rint(model)))
    assert error <= 1 and np.all(np.diff(centers) > .02)
    print("maximum independent model difference (PCM LSB)", error)
    m = score["movements"][2]
    with (ALBUM / (m["id"] + ".csv")).open() as f:
        events = list(csv.DictReader(f))
    points = m["points"]
    values = []
    for event in events:
        x = int(event["start_frame"]) / sr / m["seconds"]
        expected = np.interp(x, [p["at"] for p in points], [p["attack"] for p in points])
        value = float(event["attack"])
        assert abs(value - expected) < .00001
        values.append(value)
    assert values[0] > .80 and values[-1] < .15
    print(f"03-silt event attacks first={values[0]:.5f}, last={values[-1]:.5f}, checked all {len(values)}")
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        for p in m["points"]:
            del p["attack"]
        legacy = folder / "legacy.json"
        legacy.write_text(json.dumps(score))
        out = folder / "old-sound"
        command = [sys.executable, str(ROOT / "render.py"), "--score", str(legacy), "--out", str(out)]
        subprocess.run(command, check=True)
        assert digest(out / "03-silt.wav") == "eb6e6a47a390a7096baed446a5869a02fa730c62e2b01f645c26f263050aa2a3"
        assert digest(out / "03-silt.wav") != digest(ALBUM / "03-silt.wav")
        print("neutral default restored V1 third movement PCM/WAV SHA-256")
        m["points"][2]["attack"] = 0
        legacy.write_text(json.dumps(score))
        result = subprocess.run(command, capture_output=True, text=True)
        assert result.returncode == 2 and "03-silt.points[2].attack" in result.stderr
        capture = folder / "digital.raw"
        for name in ("attack-study", "03-silt"):
            capture.unlink(missing_ok=True)
            subprocess.run(["ffplay", "-v", "error", "-autoexit", "-nodisp", str(ALBUM / (name + ".wav"))],
                           env={**os.environ, "SDL_AUDIODRIVER": "disk", "SDL_DISKAUDIOFILE": str(capture),
                                "SDL_DISKAUDIODELAY": "1"}, check=True)
            decoded = np.fromfile(capture, "<i2").reshape(-1, 2)
            actual = load(ALBUM / (name + ".wav"))
            # SDL disk includes zero frames during initialization and drain.
            active = np.flatnonzero(np.any(decoded != 0, axis=1))
            wanted = np.flatnonzero(np.any(actual != 0, axis=1))
            assert len(active) and np.array_equal(decoded[active[0]:active[-1]+1], actual[wanted[0]:wanted[-1]+1])
            print(name, "FFplay digital full playback matched", len(wanted), "non-silent frames")


if __name__ == "__main__":
    main()
