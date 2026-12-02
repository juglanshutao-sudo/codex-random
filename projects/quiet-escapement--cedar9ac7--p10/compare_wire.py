"""Render the same release with two energy states and measure normalized decay."""
import importlib.util
import json
from pathlib import Path
import sys
import wave

import numpy as np
import render

root = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("previous", root/"versions/v2/render.py")
previous = importlib.util.module_from_spec(spec)
spec.loader.exec_module(previous)
sr = 32000
probe = dict(ring="reed", action="release", midi=62, noise_seed=123, energy_in=6)
results = {}
samples = []
for engine in ("V2", "V3"):
    for charge in (6, 14):
        probe["energy_in"] = charge
        sound = previous.timbre(probe, sr) if engine=="V2" else render.timbre(probe, sr, 16)
        def rms(start, end):
            return np.sqrt(np.mean(sound[round(start*sr):round(end*sr)]**2))
        early = rms(.04, .14)
        late = rms(.65, .85)
        results[f"{engine}_{charge}"] = {
            "early_rms_dbfs": round(20*np.log10(early), 3),
            "late_over_early_db": round(20*np.log10(late/early), 3),
        }
        samples += [sound, np.zeros(sr//4)]
assert results["V2_6"] == results["V2_14"]
assert results["V3_14"]["late_over_early_db"] > 3+results["V3_6"]["late_over_early_db"]
joined = np.concatenate(samples)
pcm = np.rint(joined/max(abs(joined))*.75*32767).astype("<i2")
with wave.open(str(root/"evidence/wire-ab.wav"), "wb") as w:
    w.setparams((1, 2, sr, 0, "NONE", "not compressed"))
    w.writeframes(pcm.tobytes())
print(json.dumps(results, indent=2))
