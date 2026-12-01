"""Independent consumer check of recorded files. Run after bench.py run."""
import argparse
import csv
import itertools
import json
import struct
import wave
from pathlib import Path

import numpy as np

from foldback import METHODS


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify(out):
    with (out/"measurements.csv").open() as f:
        rows = list(csv.DictReader(f))
    summary = json.loads((out/"verdict.json").read_text())
    require(len(rows) == len(set((r["source_hz"], r["target_hz"], r["input_hz"],
            r["method"], r["phase_rad"]) for r in rows)) == summary["rows"] == 144, "matrix coverage")
    require(all(np.isfinite(float(r[k])) for r in rows for k in ("tone_db","total_db")), "nonfinite dB")
    require(not summary["violations"] and summary["pass_cases"] == summary["stop_cases"] == 18,
            "failed or incomplete hypotheses")
    png = (out/"response.png").read_bytes()
    require(png.startswith(b"\x89PNG\r\n\x1a\n") and min(struct.unpack(">II",png[16:24]))>500, "chart")
    for scene, method in itertools.product(("two-tone","sweep"), ("source", *METHODS)):
        with wave.open(str(out/f"{scene}-{method}.wav")) as wav:
            fs = 48000 if method == "source" else 16000
            require((wav.getnchannels(),wav.getframerate(),wav.getnframes(),wav.getsampwidth())
                    == (1,fs,2*fs,2), f"PCM format: {scene} {method}")
            x = np.frombuffer(wav.readframes(wav.getnframes()), "<i2").astype(float)/32767
        require(.05 < max(abs(x)) < .5, "unexpected level")
        if scene == "two-tone" and method != "source":
            core = x[fs//4:fs//4+fs]
            tones = 2*np.abs(np.fft.rfft(core))/len(core)
            require(abs(tones[440]-.14) < .001, "reference tone level")
            if method == "linear":
                require(abs(tones[3000]-.22) < .001, "expected 3 kHz fold")
            if method == "long":
                require(tones[3000] < .0001, "unwanted 3 kHz fold")
    print("PASS: 144 unique finite cases, hypothesis counts, PNG header and dimensions,")
    print("8 PCM files, 2-second lengths, shared headroom, 440 Hz reference and 3 kHz alias.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, nargs="?", default=Path("results"))
    verify(parser.parse_args().out)
