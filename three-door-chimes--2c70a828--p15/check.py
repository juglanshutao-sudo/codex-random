"""Read mastered PCM from disk, independently inspect the edition's listening points."""
import argparse
import hashlib
import json
import wave
from pathlib import Path

import numpy as np

from acoustics import RATE, ROOT


def read(path):
    with wave.open(str(path), "rb") as wav:
        assert (wav.getframerate(), wav.getnchannels(), wav.getsampwidth()) == (RATE, 2, 2)
        return np.frombuffer(wav.readframes(wav.getnframes()), "<i2").reshape(-1, 2)


def db(x):
    return round(float(20 * np.log10(max(float(x), 1e-10))), 2)


def rms(values):
    return np.sqrt(np.mean(values**2))


def audit(folder):
    pcm = read(folder / "three-doors.wav")
    audio = pcm / 32768
    parts = [read(folder / (name+".wav")) for name in ["01-palm","02-corridor","03-vacancy"]]
    assert np.array_equal(np.vstack(parts), pcm)
    controls = {}
    for name in ("A-dry", "B-passage", "C-vacancy"):
        samples = read(folder / (name+".wav"))
        onset = [(np.flatnonzero(ch)[0] / RATE - .25)*1000 for ch in samples.T]
        controls[name] = {"first_nonzero_ms_after_source_LR": np.round(onset, 3).tolist(),
                          "correlation_LR": round(float(np.corrcoef(samples.T)[0,1]), 4)}
    assert controls["A-dry"]["correlation_LR"] == 1
    for name, expected in [("B-passage", (64,132)), ("C-vacancy", (242,176))]:
        assert np.max(np.abs(np.array(controls[name]["first_nonzero_ms_after_source_LR"])-expected)) < 1
    tail = {}
    for sec in (44.5, 45., 46., 47., 48., 49.):
        start = round(sec * RATE)
        tail[sec] = db(rms(audio[start:start+RATE//4]))
    assert tail[47.] < tail[46.] < tail[45.]
    assert np.max(abs(audio)) < 0.90 and np.all(pcm[-RATE//4:] == 0)
    return {"pcm_sha256": hashlib.sha256(pcm.tobytes()).hexdigest(), "seconds":len(pcm)/RATE,
            "frames": len(pcm), "peak_dbfs": db(np.max(np.abs(audio))),
            "chapter_pcm_concatenation_exact": True,
            "part_correlation_LR": [round(float(np.corrcoef(p.T)[0,1]),4) for p in parts],
            "last_bolt_rms_dbfs_250ms": tail, "digital_silence_report_floor_db": -200,
            "controls": controls}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", nargs="?", type=Path, default=ROOT / "audio")
    args = parser.parse_args()
    print(json.dumps(audit(args.folder), indent=2))
