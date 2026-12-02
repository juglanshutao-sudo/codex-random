"""Independent readback of a rendered folder using its published formats."""
import csv
import hashlib
import json
import math
import sys
import wave
from pathlib import Path
import numpy as np


def inspect(folder):
    manifest = json.loads((folder/"performance.json").read_text())
    with wave.open(str(folder/"performance.wav")) as w:
        rate, frames = w.getframerate(), w.getnframes()
        raw = w.readframes(frames)
        assert (w.getnchannels(), w.getsampwidth()) == (1,2)
    pcm = np.frombuffer(raw, dtype="<i2").astype(float)
    assert hashlib.sha256(raw).hexdigest() == manifest["pcm_sha256"]
    last, balance = 0, 0
    with (folder/"air.csv").open() as f:
        for row in csv.DictReader(f):
            assert int(row["start_frame"]) == last
            last = int(row["end_frame"])
            discrepancy = (float(row["reserve_in"]) + float(row["pumped"])
                           - float(row["spent"]) - float(row["spilled"]) - float(row["reserve_out"]))
            balance = max(balance, abs(discrepancy))
    assert last == frames and balance < 3e-9
    cue_db = {}
    for cue, (a,b) in manifest["cue_frames"].items():
        rms = float(np.mean((pcm[a:b]/32768)**2))**.5
        cue_db[cue] = round(20*math.log10(rms),2) if rms else None
    dry = []
    for a,b in manifest.get("unpowered_under_load_frames", manifest["empty_under_load_frames"]):
        maximum = int(np.max(np.abs(pcm[a:b])))
        assert maximum == 0
        dry.append({"start_s":round(a/rate,4),"end_s":round(b/rate,4),"max_abs_pcm":maximum})
    return {"rate_hz":rate,"frames":frames,"seconds":frames/rate,
            "peak_abs_int16":int(np.max(np.abs(pcm))),"cue_rms_dbfs":cue_db,
            "unpowered_under_load":dry,"largest_row_balance_error":balance}


if __name__=="__main__":
    print(json.dumps(inspect(Path(sys.argv[1])),indent=2))
