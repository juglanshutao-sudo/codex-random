"""Reopen, change one meeting time, reject invalid input, and detect damaged output."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import wave

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "examples" / "crossing.json"


def run(*args, code=0):
    p = subprocess.run([sys.executable, str(ROOT / "canon.py"), *map(str, args)], capture_output=True, text=True)
    assert p.returncode == code, (p.returncode, p.stderr)
    if code:
        return p.stderr.strip()
    return json.loads(p.stdout)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


with tempfile.TemporaryDirectory(dir=ROOT) as temp:
    tmp = Path(temp)
    first, again, changed = [tmp / s for s in ("first", "again", "changed")]
    initial = run("render", SOURCE, first)
    assert initial == run("verify", first)
    assert initial == run("render", first / "score.json", again)
    print("fresh process reopen and rerender: all 4 SHA-256 digests equal")
    with wave.open(str(first / "audition.wav")) as w:
        pcm = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(float).reshape(-1, 2) / 32768
    print("stereo audio RMS", np.sqrt(np.mean(pcm ** 2, axis=0)).round(5), "peak", round(float(np.max(abs(pcm))), 5))
    assert np.sqrt(np.mean(pcm ** 2, axis=0)).min() > .01
    assert np.sqrt(np.mean((pcm[:, 0] - pcm[:, 1]) ** 2)) > .01
    score = json.loads(SOURCE.read_text())
    alt = deepcopy(score)
    alt["anchors"][0]["second"] = 4.375
    path = tmp / "edit.json"
    path.write_text(json.dumps(alt))
    modified = run("render", path, changed)
    assert modified == run("verify", changed)
    assert modified["anchors"][0]["actual_second"] == 4.375
    assert modified["anchors"][1] == initial["anchors"][1]
    assert sha(first / "audition.wav") != sha(changed / "audition.wav")
    print("change A to 4.375 s, leave B at", modified["anchors"][1]["actual_second"], "s: WAV and MIDI differ")
    assert sha(first / "performance.mid") != sha(changed / "performance.mid")
    blocked = run("render", SOURCE, first, code=2)
    assert initial == run("verify", first)
    print("existing take preserved:", blocked)
    for name, change in [
        ("anchor in rest", lambda d: d["anchors"][0].update(beat=4.1)),
        ("negative speed", lambda d: d["voices"][1]["profiles"][0].__setitem__(0, -1)),
        ("duplicate time", lambda d: d["anchors"][1].update(second=3.875)),
        ("late entry", lambda d: d["voices"][0].update(entry=4)),
        ("pitch overflow", lambda d: d["voices"][0].update(transpose=90)),
    ]:
        alt = deepcopy(score)
        change(alt)
        path.write_text(json.dumps(alt))
        why = run("render", path, tmp / "rejected", code=2)
        assert not (tmp / "rejected").exists()
        print(name, "->", why)
    wav = first / "audition.wav"
    audio = bytearray(wav.read_bytes())
    audio[-1] ^= 1
    wav.write_bytes(audio)
    print("modified PCM ->", run("verify", first, code=2))
