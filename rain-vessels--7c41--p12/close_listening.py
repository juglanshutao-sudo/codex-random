"""Prepare four aligned variations of a chosen interval: master, shell, bubble, spray."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import wave

import numpy as np

from acoustics import save_wav, voice
from render import BASE, spatialise


def compare(folder, start, end, output):
    manifest = json.loads((folder/"manifest.json").read_text())
    scene = json.loads((folder/"performance.json").read_text())
    rate = scene["sample_rate"]
    if not math.isfinite(start) or not math.isfinite(end) or not 0 <= start < end <= scene["duration_s"]:
        raise ValueError("choose an interval inside the performance")
    first, last = round(start*rate), round(end*rate)
    if last-first < round(rate*0.12):
        raise ValueError("choose at least 120 ms")
    for file in ["events.csv","performance.json","rain-vessels.wav"]:
        if hashlib.sha256((folder/file).read_bytes()).hexdigest() != manifest["sha256"][file]:
            raise ValueError(f"performance checksum changed for {file}")
    with wave.open(str(folder/"rain-vessels.wav")) as src:
        src.setpos(first)
        master = np.frombuffer(src.readframes(last-first),"<i2").reshape(-1,2).astype(float)/32767
    with (folder/"events.csv").open(encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    # Retain up to the longest reflection before the selection. Include earlier
    # triggers whose modal tails enter that buffer, including a drop in the previous section.
    pre = max(0,first-math.ceil(0.068*rate))
    selected = [r for r in rows if pre-math.ceil(1.8*rate) < int(r["sample"]) < last]
    layers = {name: np.zeros((last-first,2)) for name in ("ring","bubble","spray")}
    for vessel in scene["vessels"]:
        hits = [r for r in selected if r["vessel"]==vessel["id"]]
        for name, stereo in layers.items():
            dry = np.zeros(last-pre)
            for row in hits:
                onset = int(row["sample"])
                note = voice(vessel,float(row["fill_before"]),float(row["volume"]),
                             float(row["selector"]),int(row["grain_seed"]), rate, solo=name)
                begin = max(pre,onset)
                stop = min(last,onset + len(note))
                if begin < stop:
                    dry[begin-pre:stop-pre] += note[begin-onset:stop-onset]
            stereo += spatialise(dry,vessel,rate)[first-pre:] * manifest["common_gain"]
    difference = float(np.max(np.abs((sum(layers.values())-master)*32767)))
    if difference > 0.501:
        raise ValueError(f"components do not match the selected master ({difference:.4f} LSB)")
    # All panels share one gain and the same unintrusive edit handles.
    parts = {"full":master,**layers}
    maximum = max(np.max(np.abs(a)) for a in parts.values())
    gain = min(1,0.98/maximum) if maximum else 1
    edge = np.ones(last-first)
    fade = round(rate*0.010)
    rise = 0.5-0.5*np.cos(np.linspace(0,np.pi,fade))
    edge[:fade], edge[-fade:] = rise, rise[::-1]
    gap = round(rate*0.42)
    audio = []
    cues = []
    pos = 0
    for key, data in parts.items():
        if audio:
            audio.append(np.zeros((gap,2)))
            pos += gap
        panel = data * (gain*edge[:,None])
        audio.append(panel)
        cues.append(dict(component=key,start_frame=pos,end_frame=pos+len(panel),
                         start_s=pos/rate,end_s=(pos+len(panel))/rate,
                         rms=float(np.sqrt(np.mean(panel**2)))))
        pos += len(panel)
    output.mkdir(parents=True,exist_ok=True)
    destination = output/"close-listening.wav"
    save_wav(destination,np.concatenate(audio),rate)
    report = dict(source_master_sha256=manifest["sha256"]["rain-vessels.wav"],
                  source_seed=manifest["seed"],rate=rate,source_frames=[first,last],
                  source_interval_s=[first/rate,last/rate],source_onsets=sum(first<=int(r["sample"])<last for r in rows),
                  max_reconstruction_error_lsb=difference,panel_gain=gain,fade_ms=10,panels=cues,
                  study_sha256=hashlib.sha256(destination.read_bytes()).hexdigest())
    (output/"cue-sheet.json").write_text(json.dumps(report,indent=2)+"\n")
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--edition",type=Path,default=BASE/"edition")
    p.add_argument("--start",type=float,default=12.7)
    p.add_argument("--end",type=float,default=15.7)
    p.add_argument("--out",type=Path,default=BASE/"study")
    args = p.parse_args()
    try:
        result = compare(args.edition,args.start,args.end,args.out)
    except (ValueError,OSError,KeyError) as err:
        p.exit(2,f"study error: {err}\n")
    print(json.dumps(result,indent=2))
