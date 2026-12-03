"""Rerender the six room-resonance sends muted, and audition the final door latch A/B."""
import contextlib
import csv
import hashlib
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
import wave

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from acoustics import RATE
from check import db, read, rms
from render import render


def characterize(samples):
    raw = samples / 32768
    window = raw[47*RATE:48*RATE] * np.hanning(RATE)[:, None]
    power = np.abs(np.fft.rfft(window, 8*RATE, axis=0))**2
    freq = np.fft.rfftfreq(8*RATE, 1/RATE)
    band = (freq >= 140) & (freq <= 155)
    return {"rms_47s_250ms_dbfs": db(rms(raw[47*RATE:47*RATE+RATE//4])),
            "peak_hz_LR_47_48s_in_140_155hz": freq[band][np.argmax(power[band], axis=0)].tolist(),
            "energy_fraction_140_155_hz_47_48s": round(float(power[band].sum()/power.sum()), 5)}


def compare():
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        for name in ("spaces.json", "score.json"):
            shutil.copy2(ROOT / name, folder / name)
        with (ROOT / "phrases.csv").open() as fp:
            reader = csv.DictReader(fp)
            rows = list(reader)
            fields = reader.fieldnames
        with (folder / "phrases.csv").open("w", newline="") as fp:
            writer = csv.DictWriter(fp, fieldnames=fields)
            writer.writeheader()
            for row in rows:
                row["ring"] = "0"
                writer.writerow(row)
        with contextlib.redirect_stdout(io.StringIO()):
            render(folder, folder / "muted")
            render(ROOT, folder / "active")
        master = Path("three-doors.wav")
        muted = (folder / "muted" / master).read_bytes()
        active = (folder / "active" / master).read_bytes()
        assert active == (ROOT / "audio" / master).read_bytes()
        report = {"muted_wav_sha256": hashlib.sha256(muted).hexdigest(),
                  "active_wav_sha256": hashlib.sha256(active).hexdigest()}
        chunks = []
        for label in ("muted", "active"):
            pcm = read(folder / label / master)
            report[label] = characterize(pcm)
            # Keep both at original master level. Smooth only the cut boundaries.
            excerpt = pcm[44*RATE:round(49.5*RATE)].astype(float)
            ramp = np.linspace(0, 1, RATE//100)[:, None]
            excerpt[:len(ramp)] *= ramp
            excerpt[-len(ramp):] *= ramp[::-1]
            chunks.append(np.rint(excerpt).astype("<i2"))
        pause = np.zeros((round(.75 * RATE), 2), dtype="<i2")
        reel = np.concatenate([chunks[0], pause, chunks[1]])
        with wave.open(str(Path(__file__).with_name("latch-AB.wav")), "wb") as f:
            f.setparams((2, 2, RATE, 0, "NONE", "not compressed"))
            f.writeframes(reel.tobytes())
        assert report["active"]["rms_47s_250ms_dbfs"] - report["muted"]["rms_47s_250ms_dbfs"] > 10
        left, right = report["active"]["peak_hz_LR_47_48s_in_140_155hz"]
        assert 1 < right - left < 2.5
        return report


if __name__ == "__main__":
    print(json.dumps(compare(), indent=2))
