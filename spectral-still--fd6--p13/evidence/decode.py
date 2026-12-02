"""Verify the committed masters using FFmpeg's independent WAV decoder."""
import hashlib
import json
from pathlib import Path
import subprocess
import wave

import numpy as np

directory = Path(__file__).resolve().parents[1]/"examples"
rows = {}
for name in ("plate", "thaw", "thaw-long", "thaw-marked"):
    wav = directory/f"{name}.wav"
    raw = subprocess.check_output(["ffmpeg","-nostdin","-loglevel","error","-i",str(wav),
                                   "-map","0:a:0","-c:a","pcm_s16le","-f","s16le","pipe:1"])
    with wave.open(str(wav),"rb") as reader:
        n = reader.getnframes()
        rate = reader.getframerate()
        if reader.readframes(n) != raw:
            raise ValueError(f"decoder disagreement on {name}")
    x = np.frombuffer(raw,"<i2").astype(float)/32768
    row = dict(frames=n, duration_s=n/rate, decoded_pcm_sha256=hashlib.sha256(raw).hexdigest(),
               peak=float(max(abs(x))), rms=float(np.sqrt(np.mean(x**2))), first=float(x[0]),last=float(x[-1]))
    if name != "plate":
        record=json.loads((directory/f"{name}.ledger.json").read_bytes())
        def digest(p):
            return hashlib.sha256(p.read_bytes()).hexdigest()
        assert record["output_sha256"]==digest(wav)
        assert record["source_sha256"]==digest(directory/"plate.wav")
        assert record["score_sha256"]==digest(directory/f"{name}.json")
        assert n==record["output_frames"]
        row["gestures"]=[]
        for g in record["gestures"]:
            y = x[g["out_start"]:g["out_end"]]
            row["gestures"].append(dict(id=g["id"], frames=len(y),
                                         peak=float(max(abs(y))),rms=float(np.sqrt(np.mean(y**2)))))
    rows[name]=row
print(json.dumps(rows,indent=2))
