"""End-to-end CLI, full PCM decode, source/read bounds and parameter hearing test."""
import copy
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
SCORE = json.loads((ROOT / "score.json").read_text())
sr = SCORE["sample_rate"]


def cli(out, score=None, success=True):
    args = [sys.executable, str(ROOT / "render.py"), "--out", str(out)]
    if score:
        args.extend(["--score", str(score)])
    result = subprocess.run(args, capture_output=True, text=True)
    assert (result.returncode == 0) == success, (args, result.stderr)
    return result


def data(path):
    with wave.open(str(path)) as stream:
        assert stream.getsampwidth() == 2
        assert stream.getframerate() == sr
        channels = stream.getnchannels()
        return np.frombuffer(stream.readframes(stream.getnframes()), "<i2").reshape(-1, channels)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    print(subprocess.check_output(["ffmpeg", "-version"], text=True).splitlines()[0])
    for path in sorted(ALBUM.glob("*.wav")):
        decoded = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(path), "-f", "s16le", "-"])
        assert decoded == data(path).tobytes()
        subprocess.run(["ffplay", "-v", "error", "-autoexit", "-nodisp", "-t", "0.5", str(path)],
                       env={**os.environ, "SDL_AUDIODRIVER": "dummy"}, check=True)
        print(path.name, "decode bytes", len(decoded), "ffplay SDL dummy 0.5s OK")
    for movement in SCORE["movements"]:
        name = movement["id"]
        audio = data(ALBUM / (name + ".wav"))
        assert audio.shape == (round(sr * movement["seconds"]), 2)
        assert np.all(audio[[0, -1]] == 0)
        assert 20000 < np.max(np.abs(audio.astype(int))) <= 27852
        rms = np.sqrt(np.mean((audio / 32768)**2, axis=0))
        assert np.min(rms) > 0.005 and np.any(audio[:, 0] != audio[:, 1])
        with (ALBUM / (name + ".csv")).open() as file:
            events = list(csv.DictReader(file))
        prev = -1
        for event in events:
            start, n = int(event["start_frame"]), int(event["frames"])
            read, rate = float(event["source_frame"]), float(event["rate"])
            assert 0 <= start < start + n <= len(audio) and start > prev
            assert all(-1e-8 <= v <= sr * 4 - 1 + 1e-8 for v in (read, read + rate * (n - 1)))
            prev = start
        print(name, "grains", len(events), "L/R RMS dBFS", np.round(20 * np.log10(rms), 2),
              "SHA-256", sha(ALBUM / (name + ".wav")))
    cells = np.split(data(ALBUM / "comparison.wav"), 4)
    assert all(len(cell) == round(2.4 * sr) for cell in cells)
    assert len({cell.tobytes() for cell in cells}) == 4
    print("A/B active frame fractions", [round(np.mean(cell[:, 0] != 0).item(), 3) for cell in cells])
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        replay = work / "replay"
        cli(replay)
        assert {p.name for p in replay.iterdir()} == {p.name for p in ALBUM.iterdir()}
        assert all(sha(p) == sha(ALBUM / p.name) for p in replay.iterdir())
        assert "new output folder" in cli(replay, success=False).stderr
        changed = copy.deepcopy(SCORE)
        changed["movements"][0]["seed"] += 1
        path = work / "edited.json"
        path.write_text(json.dumps(changed))
        cli(work / "edited", path)
        assert sha(work / "edited/01-rime.wav") != sha(ALBUM / "01-rime.wav")
        assert sha(work / "edited/02-thaw.wav") == sha(ALBUM / "02-thaw.wav")
        changed["movements"][0]["points"][1]["at"] = 0
        path.write_text(json.dumps(changed))
        assert "increase" in cli(work / "invalid", path, success=False).stderr
        assert not (work / "invalid").exists()
        path.write_text("{")
        cli(work / "invalid", path, success=False)
    print("Independent process replay of all files, seed isolation, existing target and invalid scores passed.")


if __name__ == "__main__":
    main()
