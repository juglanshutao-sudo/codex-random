"""Decode the distributed FLAC stems independently and sum against the PCM master."""
from pathlib import Path
import hashlib
import subprocess
import wave

import numpy as np

folder = Path(__file__).resolve().parents[1] / "recording"
with wave.open(str(folder / "sundial.wav")) as f:
    rate, frames = f.getframerate(), f.getnframes()
    master = np.frombuffer(f.readframes(frames), "<i2").reshape(-1,2)
total = np.zeros(master.shape, dtype=np.int32)
for file in sorted((folder/"voices").glob("*.flac")):
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(file), "-f", "s16le", "-"])
    samples = np.frombuffer(raw, "<i2").reshape(-1,2)
    assert master.shape == samples.shape
    total += samples
    print(f"{file.name}: {len(samples)} frames; first nonzero frame "
          f"{np.flatnonzero(samples.any(axis=1))[0]}; raw PCM SHA-256 {hashlib.sha256(raw).hexdigest()}")
error = np.abs(total - master)
print(f"stereo frames={frames}; rate={rate}; max difference={error.max()} PCM unit; "
      f"exactly reconstructed samples={np.count_nonzero(error==0)}/{error.size}")
assert error.max() <= 1
