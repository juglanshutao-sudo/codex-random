"""Verify the rendered WAV and printed ledger without importing the composer."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import wave

import numpy as np


def audit(folder):
    m = json.loads((folder / "score.json").read_text())
    with wave.open(str(folder / "audio.wav")) as w:
        assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (44100, 2, 2)
        assert w.getnframes() == round(44100 * (m["clock_seconds"] + m["tail_seconds"]))
        raw = w.readframes(w.getnframes())
    assert hashlib.sha256(raw).hexdigest() == m["pcm_sha256"]
    pcm = np.frombuffer(raw, dtype="<i2").reshape(-1, 2).astype(float)/32768
    with (folder / "beats.csv").open() as f:
        rows = list(csv.DictReader(f))
    n = m["beats"]
    dur = m["clock_seconds"]
    max_error = 0
    lag = {}
    for part in m["parts"]:
        hits = [r for r in rows if r["part"] == part["name"]]
        assert [int(hits[i]["beat"]) for i in (0, -1)] == [0, n]
        assert [int(hits[i]["frame"]) for i in (0, -1)] == [0, round(dur*44100)]
        assert all(int(b["frame"]) > int(a["frame"]) for a, b in zip(hits, hits[1:]))
        offset = []
        for r in hits:
            f, k, d = int(r["frame"]), int(r["beat"]), part["drift"]
            u = f / (dur*44100)
            phase = lambda x: n*x + d*math.sin(math.pi*x)**2
            h = .50001/(dur*44100)
            assert phase(u-h) <= k <= phase(u+h)
            max_error = max(max_error, abs(phase(u)-k))
            offset.append((f/44100 - dur*k/n)*1000)
        lag[part["name"]] = [round(min(offset), 3), round(max(offset), 3)]
    rms = np.sqrt(np.mean(pcm**2, axis=0))
    peak = np.abs(pcm).max()
    dc = np.abs(np.mean(pcm, axis=0)).max()
    assert .035 < min(rms) <= max(rms) < .5
    assert .6 < peak < .91 and dc < .002
    assert np.max(np.abs(pcm[-400:])) < .001
    db = lambda x: np.round(20*np.log10(x), 3).tolist()
    return dict(movement=m["movement"], seed=m["seed"], frames=len(pcm), seconds=len(pcm)/44100,
                attacks=len(rows), pcm_sha256=m["pcm_sha256"], sample_peak_dbfs=db(peak),
                channel_rms_dbfs=db(rms), max_abs_dc=round(float(dc),8),
                max_beat_residual=round(max_error,8), lead_lag_ms=lag,
                reunion_frame=round(dur*44100), last_400_frames_peak=float(np.abs(pcm[-400:]).max()))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("takes", type=Path, nargs="+")
    args = p.parse_args()
    print(json.dumps([audit(f) for f in args.takes], indent=2))
