"""Render author-written pitches to PCM stems and chaptered listening editions."""
import argparse
import csv
import json
import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt
from study import make_edition

ROOT = Path(__file__).resolve().parent
FS = 48000
STEMS = ("master", "x", "y", "product", "difference")
LABELS = ("合奏 / Concert", "左舷干声 / X", "右舷干声 / Y", "双边带乘积 / X times Y", "滤出差频 / Lower sideband")
# X, Y, low-passed product, high-passed product. Mix gains do not feed back into X or Y.
MIX = {
    "left": (.62, .015, 0, 0), "right": (.025, .61, 0, 0),
    "reveal": (.26, .23, 1.00, .20), "shallow": (.37, .25, .57, .13),
    "deep": (.085, .095, 1.25, .09), "flashes": (.26, .23, .99, .40),
    "recede": (.33, .28, .95, .14), "alone": (0, 0, 1.26, 0),
}
# Relative onset and gate per bow, scored independently.
SHAPES = {
    "call": (0, .89, .13, .80), "reply": (.17, .83, 0, .96),
    "overlap": (.025, .94, 0, .98), "tail": (0, .94, .035, .98),
    "cut": (0, .80, .075, .86), "final": (.015, .99, 0, .99),
}

def pitch(name):
    m = re.fullmatch(r"([A-G])([#b]?)(-?\d+)", name)
    if not m:
        raise ValueError(f"Invalid pitch: {name}")
    step = {"C":0,"D":2,"E":4,"F":5,"G":7,"A":9,"B":11}[m[1]]
    midi = (int(m[3])+1)*12 + step + {"":0,"#":1,"b":-1}[m[2]]
    return 440 * 2**((midi-69)/12)

def carriers(anchor, center, low):
    if anchor == "x":
        a,b = center, center+low
    elif anchor == "y":
        a,b = center-low, center
    elif anchor == "mid":
        a,b = center-low/2, center+low/2
    else:
        raise ValueError(f"Unknown anchor {anchor}")
    if low < 50 or min(a,b) <= 0 or a+b >= FS/2:
        raise ValueError("Difference below 50 Hz, invalid carrier or sideband beyond Nyquist")
    return a,b

def env(n, delay, gate, attack, release):
    t = np.arange(n)/FS
    start, end = delay*n/FS, gate*n/FS
    up = np.clip((t-start)/attack, 0, 1)
    down = np.clip((end-t)/release, 0, 1)
    return np.sin(up*np.pi/2)**2 * np.sin(down*np.pi/2)**2

def oscillator(n, hz, phase, previous_hz, first):
    f = np.full(n, hz, dtype=float)
    glide = min(round(.022*FS),n)
    if not first:
        f[:glide] = np.linspace(previous_hz,hz,glide)
    increments = 2*np.pi/FS*f
    phase_path = phase + np.cumsum(increments) - increments
    return np.sin(phase_path), (phase+increments.sum()) % (2*np.pi)

def place(mono, pan, left_echo, right_echo):
    theta = (pan+1)*np.pi/4
    out = np.column_stack((mono*np.cos(theta), mono*np.sin(theta)))
    for c,ms in enumerate((left_echo,right_echo)):
        delay = round(FS*ms/1000)
        out[delay:,c] += .115*mono[:-delay]
    return out

def write_wav(path, x):
    if not np.isfinite(x).all() or np.max(np.abs(x)) >= 1:
        raise ValueError(f"Clipping or nonfinite samples in {path}")
    wavfile.write(path, FS, np.round(x*32767).astype(np.int16))

def render(score, stems, report):
    chunks = {k: [] for k in STEMS}
    events, chapters = [], []
    clock = 0
    for m in score["movements"]:
        movement_start = clock
        elapsed_beats = 0.
        phase = [0., .81]
        old = [0., 0.]
        x_notes, y_notes, mix_notes = [], [], []
        for p in m["phrases"]:
            notes = list(zip(p["low"].split(), p["anchor_notes"].split(),
                             map(float,p["beats"].split()), strict=True))
            for idx,(bass,anchor,beats) in enumerate(notes):
                start = movement_start + round(elapsed_beats*60/m["bpm"]*FS)
                elapsed_beats += beats
                stop = movement_start + round(elapsed_beats*60/m["bpm"]*FS)
                n = stop-start
                low = pitch(bass)
                a,b = carriers(m["anchor"],pitch(anchor),low)
                sx,phase[0] = oscillator(n,a,phase[0],old[0],not x_notes)
                sy,phase[1] = oscillator(n,b,phase[1],old[1],not y_notes)
                old = [a,b]
                dx,gx,dy,gy = SHAPES[p["shape"]]
                ax = .71*(1.0,.79,.91,.82,.90)[idx%5]
                ay = .73*(.89,1.,.81,.91)[idx%4]
                release = .85 if p["shape"] == "final" and idx == len(notes)-1 else .10
                x_notes.append(ax*sx*env(n,dx,gx,.034,release))
                y_notes.append(ay*sy*env(n,dy,gy,.066,release))
                g = np.tile(MIX[p["mix"]],(n,1))
                if p["mix"] == "reveal":
                    g[:,2:] *= np.minimum(1.,(idx+np.arange(n)/n)/2)[:,None]
                if p["mix"] == "recede":
                    g[:,[0,1,3]] *= (1-(idx+np.arange(n)/n)/len(notes))[:,None]
                mix_notes.append(g)
                events.append(dict(movement=m["id"],phrase=p["name"],mix=p["mix"],
                                   low_note=bass,start_sample=start,end_sample=stop,
                                   x_hz=round(a,6),y_hz=round(b,6),difference_hz=round(low,6),
                                   sum_hz=round(a+b,6),beats=beats))
        tail = np.zeros(round(m["gap"]*FS))
        x = np.concatenate([*x_notes,tail])
        y = np.concatenate([*y_notes,tail])
        g = np.concatenate([*mix_notes,np.tile(mix_notes[-1][-1],(len(tail),1))])
        prod = x*y
        diff = sosfilt(butter(8,400,fs=FS,output="sos"),prod)
        upper = sosfilt(butter(6,720,fs=FS,btype="highpass",output="sos"),prod)
        master = (place(x*g[:,0],-.61,73,117) + place(y*g[:,1],.54,131,89)
                  + .85*(diff*g[:,2])[:,None] + place(upper*g[:,3],.11,99,157))
        for k,v in zip(STEMS,(master,x,y,prod,diff)):
            chunks[k].append(v)
        clock += len(x)
        chapters.append((movement_start,clock,m["id"]+" · "+m["name"]))
    for k in STEMS:
        write_wav(stems/(k+".wav"),np.concatenate(chunks[k]))
    with (report/"notes.csv").open("w",newline="") as f:
        w = csv.DictWriter(f,fieldnames=events[0])
        w.writeheader()
        w.writerows(events)
    return chapters

def encode(stems, dest, chapters):
    with tempfile.TemporaryDirectory() as tmp:
        metadata = Path(tmp)/"chapters.txt"
        lines = [";FFMETADATA1","title=第三部在水下","artist=Submerged Third"]
        for start,end,name in chapters:
            lines += ["[CHAPTER]",f"TIMEBASE=1/{FS}",f"START={start}",f"END={end}",f"title={name}"]
        metadata.write_text("\n".join(lines)+"\n")
        base = ["ffmpeg","-y","-hide_banner","-loglevel","error"]
        meta = ["-f","ffmetadata","-i",str(metadata)]
        subprocess.run(base+["-i",str(stems/"master.wav")]+meta+
                       ["-map","0:a","-map_chapters","1","-map_metadata","1","-c:a","aac",
                        "-b:a","128k","-movflags","+faststart",str(dest/"concert.m4a")],check=True)
        streams, maps = [], []
        for i,(k,label) in enumerate(zip(STEMS,LABELS)):
            streams.extend(["-i",str(stems/(k+".wav"))])
            maps.extend(["-map",f"{i}:a",f"-metadata:s:a:{i}",f"title={label}"])
        subprocess.run(base+streams+meta+maps+
                       ["-map_metadata","5","-map_chapters","5","-c:a","libopus","-b:a","40k",
                        "-b:a:0","96k","-disposition:a:0","default",str(dest/"listening-room.mka")],check=True)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stems",type=Path,help="keep the five sample-aligned PCM WAVs here")
    parser.add_argument("--release",type=Path,default=ROOT/"release")
    parser.add_argument("--evidence",type=Path,default=ROOT/"evidence")
    args = parser.parse_args()
    for directory in (args.release,args.evidence):
        directory.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        stems = args.stems or Path(tmp)
        stems.mkdir(parents=True,exist_ok=True)
        chapters = render(json.loads((ROOT/"score.json").read_text()),stems,args.evidence)
        encode(stems,args.release,chapters)
        make_edition(stems,args.release,args.evidence)
    print("48 kHz |",round(chapters[-1][1]/FS,3),"s |",len(chapters),"movements")

if __name__ == "__main__":
    main()
