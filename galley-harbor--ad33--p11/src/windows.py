"""Produce time-aligned, loudness-matched listening windows from final PCM."""
import hashlib
import json
import re
import subprocess
from pathlib import Path

import numpy as np

from foley import RATE


def measure(samples):
    proc=subprocess.run(["ffmpeg","-hide_banner","-nostats","-f","s16le","-ar",str(RATE),"-ac","1",
                         "-i","pipe:0","-af","loudnorm=print_format=json","-f","null","-"],
                        input=samples.astype("<i2").tobytes(),stderr=subprocess.PIPE,check=True)
    values=json.loads(re.search(r'\{[^{}]*"input_i"[^{}]*\}',proc.stderr.decode()).group())
    loudness=float(values["input_i"]);peak=float(values["input_tp"])
    if not np.isfinite(loudness) or not np.isfinite(peak):
        raise ValueError("window is too quiet for BS.1770 integrated loudness")
    return loudness,peak


def write_blind_timing(out, report):
    timing = []
    for row in report:
        item = {key: row[key] for key in ("number", "start_frame", "frames", "anchor_offset")}
        folder = out / "audio/windows" / f"{row['number']:02d}"
        item["source_sha256"] = {
            name: hashlib.sha256((folder / (name + ".flac")).read_bytes()).hexdigest()
            for name in ("one", "two", "dry")
        }
        timing.append(item)
    payload = json.dumps(timing, separators=(",", ":"))
    (out / "blind-timing.js").write_text("window.blindTiming=" + payload + ";\n")


def make_windows(out,anchors,mixes,dry,encode):
    root=out/"audio/windows"
    report=[]
    for i,a in enumerate(anchors):
        start=max(0,a["start_frame"]-4*RATE)
        end=min(len(dry),a["start_frame"]+a["sample_count"]+4*RATE)
        # Isolate this source even when a custom score places neighboring anchors nearby.
        isolated=np.zeros(end-start,dtype="<i2")
        offset=a["start_frame"]-start
        isolated[offset:offset+a["sample_count"]]=dry[a["start_frame"]:a["start_frame"]+a["sample_count"]]
        signals={"one":mixes["harbor"][start:end],"two":mixes["galley"][start:end],"dry":isolated}
        meters={part:measure(samples) for part,samples in signals.items()}
        target=min([-24.0]+[loud-1.5-peak for loud,peak in meters.values()])
        folder=root/f"{i+1:02d}"
        folder.mkdir(parents=True,exist_ok=True)
        row={"number":i+1,"start_frame":start,"frames":end-start,"anchor_offset":offset,
             "target_lufs":round(target,2),"parts":{},"key":[a["harbor"],a["galley"]],"hand":a["hand"]}
        for part,signal in signals.items():
            loud,peak=meters[part]
            gain=10**((target-loud)/20)
            pcm=np.rint(signal.astype("float64")*gain)
            if np.max(np.abs(pcm))>32767:raise ValueError("window peak overflow")
            pcm=pcm.astype("<i2")
            final_loud,final_peak=measure(pcm)
            encode(folder/(part+".flac"),pcm)
            row["parts"][part]={"input_lufs":loud,"input_true_peak":peak,"gain":round(gain,10),
                                "output_lufs":final_loud,"output_true_peak":final_peak}
        report.append(row)
    (root/"levels.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    (out/"blind-data.js").write_text("window.blindWindows="+json.dumps(report,ensure_ascii=False,separators=(",",":"))+";\n")
    write_blind_timing(out, report)
