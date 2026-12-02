"""Run from Programme Level project root. Generate equal-length stereo WAV deliveries."""
import csv
import hashlib
import json
import math
import struct
import subprocess
import sys
import tempfile
import wave
from pathlib import Path


def write_wave(path, hot):
    rate = 48000
    pcm = bytearray()
    for i in range(54000):
        t = i / rate
        gain_l = .97 if hot and .153 <= t < .168 else .12
        gain_r = .97 if hot and .755 <= t < .776 else .12
        v = math.sin(2*math.pi*1000*t) * 32767
        pcm.extend(struct.pack("<hh", round(gain_l*v), round(gain_r*v)))
    with wave.open(str(path), "wb") as out:
        out.setparams((2, 2, rate, 0, "NONE", "")); out.writeframes(pcm)


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    media = root / "show.wav"
    manifest = root / "manifest.csv"
    manifest.write_text("programme,date,track,file,audio_index,language,profile\n"
                        "Check,2026-12-01,Stereo,show.wav,0,,test\n")
    profiles = root / "p.json"
    profiles.write_text(json.dumps({"test":{"target_lufs":-23,"tolerance_lu":40,"max_dbtp":-1,"dual_mono":False}}))
    for label, previous, changed in [("first",None,False),("same","first",False),("new","first",True)]:
        if label != "same":
            write_wave(media, changed)
        extra = ["--previous",str(root/previous/"ledger.json")] if previous else []
        p = subprocess.run([sys.executable,"-B","ledger.py",manifest,profiles,root/label,*extra],
                           capture_output=True, text=True)
        assert p.returncode == int(changed), (p.returncode,p.stdout,p.stderr)
        item = json.loads((root/label/"ledger.json").read_text())["rows"][0]
        assert item["source_sha256"] == hashlib.sha256(media.read_bytes()).hexdigest()
        print(label,item["source_comparison"],item["issues"],media.stat().st_size,item["true_peak_dbtp"])
        if label == "same":
            assert item["source_comparison"] == "unchanged"
        if changed:
            assert {"SOURCE_REPLACED","TRUE_PEAK_HIGH"} <= set(item["issues"])
            spans = [(e["start_s"],e["end_s"],e["channels"]) for e in item["peak_trace"]["events"]]
            assert spans == [(.1,.2,[1]),(.7,.8,[2])], spans
            with (root/label/"peak-events.csv").open(encoding="utf-8-sig") as f:
                assert len(list(csv.DictReader(f))) == 2
            print("two independent channel windows:",spans)
