"""Independently reopen CLI renders of the antiphase example reported at review."""
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import wave

root = Path(__file__).resolve().parents[1]
with TemporaryDirectory() as directory:
    temp = Path(directory)
    source = temp / "antiphase.wav"
    with wave.open(str(source), "wb") as wav:
        wav.setparams((2, 2, 8000, 8000, "NONE", "not compressed"))
        cycle = struct.pack("<hh", 3000, -3000) * 8 + struct.pack("<hh", -3000, 3000) * 8
        wav.writeframes(cycle * 500)
    score = json.loads((root / "samples/rain-ruler.json").read_text())
    measurements = {}
    for mode in ("mid", "auto", "side", "right"):
        score["source_channel"] = mode
        score_file = temp / "score.json"
        score_file.write_text(json.dumps(score))
        out = temp / mode
        cmd = [sys.executable, "-B", str(root / "grain.py")]
        subprocess.run(cmd + ["render", str(source), str(score_file), str(out)], check=True, capture_output=True)
        recipe = json.loads((out / "recipe.json").read_text())
        with wave.open(str(out / "mix.wav")) as wav:
            pcm = wav.readframes(wav.getnframes())
            peak = max(abs(x[0]) for x in struct.iter_unpack("<h", pcm))
            measurements[mode] = peak
            print(mode, "route", recipe["channel_used"], "frames", wav.getnframes(), "peak", peak,
                  "PCM sha256", hashlib.sha256(pcm).hexdigest())
        again = temp / f"replay-{mode}"
        subprocess.run(cmd + ["replay", str(source), str(out / "recipe.json"), str(again)], check=True, capture_output=True)
        assert (again / "mix.wav").read_bytes() == (out / "mix.wav").read_bytes()
    assert measurements["mid"] == 0
    assert measurements["auto"] == measurements["side"] == measurements["right"] > 0
