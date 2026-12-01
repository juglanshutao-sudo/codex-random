"""A deterministic, score-driven chamber organ. Requires Python 3.10+ and NumPy."""
import argparse
import csv
from dataclasses import asdict, dataclass
import json
import math
from pathlib import Path
import re
import wave

import numpy as np

from atlas import draw

ROOT = Path(__file__).resolve().parent
RATE = 32000
CONTROL = 200
TAIL = 1.25


@dataclass(frozen=True)
class Note:
    rank: str
    midi: int
    start: float
    duration: float
    bar: int


def midi(pitch):
    tag = re.fullmatch(r"([A-G])([b#]?)([0-8])", pitch)
    if not tag:
        raise ValueError(f"unrecognized pitch {pitch}")
    name, accidental, octave = tag.groups()
    return 12*(int(octave)+1)+"C D EF G A B".index(name)+{"b":-1, "#":1, "":0}[accidental]


def read_score(path, stops):
    notes, bars = [], []
    position = 0.
    with path.open(encoding="utf-8") as handle:
        for line, row in enumerate(csv.DictReader(handle, delimiter="\t"), 1):
            bpm, pump = float(row["bpm"]),float(row["pump"])
            if int(row["bar"]) != line or not 20 <= bpm <= 240 or not .3 <= pump <= 2:
                raise ValueError(f"bar {line}: invalid bar number, tempo or pump")
            bars.append(dict(bar=line, section=row["section"], start=position, pump=pump, bpm=bpm))
            for name in stops:
                cursor = 0.
                for cell in row[name].split():
                    pitch, beats = cell.split("/")
                    beats = float(beats)
                    if not math.isfinite(beats) or beats <= 0:
                        raise ValueError(f"bar {line}: invalid duration {cell}")
                    if pitch != "r":
                        for voice in pitch.split("+"):
                            notes.append(Note(name, midi(voice), position+cursor*60/bpm,
                                              beats*60/bpm, line))
                    cursor += beats
                if abs(cursor-4) > 1e-6:
                    raise ValueError(f"bar {line}: {name} has {cursor} beats")
            position += 240/bpm
    if not notes:
        raise ValueError("score contains no notes")
    return notes, bars, position+TAIL


def wind(notes, bars, duration, stops, mode):
    t = np.arange(math.ceil(duration*CONTROL)+1)/CONTROL
    load = np.zeros(len(t))
    for n in notes:
        start = int(round(n.start*CONTROL))
        end = min(len(t), int(round((n.start+n.duration+.06)*CONTROL))+1)
        age = t[start:end]-n.start
        valve = np.clip(age/.028,0,1)*np.clip((n.duration+.06-age)/.06,0,1)
        load[start:end] += valve*stops[n.rank]["flow"]
    # The scored treadle is interpolated between bar lines. It keeps the same
    # motion in both experiments; the finite reservoir responds to the load.
    supply = np.interp(t,[b["start"] for b in bars],[b["pump"] for b in bars])
    p = np.ones(len(t))
    if mode == "shared":
        for i in range(1,len(p)):
            prev=p[i-1]
            p[i] = prev+(1.6*(supply[i-1]-prev)-.19*load[i-1]*math.sqrt(prev))/CONTROL
    return t,load,supply,p


def render(notes, bars, duration, stops, seed, mode="shared", solo=None):
    if not 0 <= seed < 2**32:
        raise ValueError("seed must be an unsigned 32-bit integer")
    grid, load, supply, pressure = wind(notes,bars,duration,stops,mode)
    direct=np.zeros((math.ceil(duration*RATE),2))
    for n in notes:
        if solo and n.rank != solo:
            continue
        stop=stops[n.rank]
        onset=round(n.start*RATE)
        end=min(len(direct), onset+math.ceil((n.duration+stop["release"])*RATE))
        x=np.arange(end-onset)/RATE
        p=np.interp(onset/RATE+x,grid,pressure)
        rng=np.random.default_rng([seed, sum(n.rank.encode()), n.midi, onset])
        tone=440*2**((n.midi-69)/12)
        # Wide, low pipes speak more slowly. The supply available as the
        # pallet opens sets the transient, independently of steady-state sag.
        octaves=(n.midi-62)/12
        speech_time=stop["attack"]*2**(-stop.get("attack_octave",0)*octaves)
        speech_time*=1+stop.get("wind_attack",0)*(1-p[0])
        attack=1-np.exp(-4*x/speech_time)
        release=np.clip(1-np.maximum(0,x-n.duration)/stop["release"],0,1)**2
        freq=tone*2**((stop["bend"]*(p-1) - 13*np.exp(-x/.034))/1200)
        phase=2*np.pi*np.cumsum(freq)/RATE
        wavelet=np.zeros(len(x))
        for h,weight in enumerate(stop["partials"],1):
            if tone*h >= RATE*.47:
                break
            # Voicing across the compass: upper keys taper the bright partials.
            registration=2**(-stop.get("spectral_octave",0)*octaves*np.log2(h))
            color=registration*p**(.25*(h-1))
            speech=1-np.exp(-4*x/(speech_time*(.75+.28*h)))
            wavelet += weight*speech*color*np.sin(h*phase+rng.uniform(-.2,.2))
        noise=rng.normal(0,1,len(x))
        edged=np.r_[0,np.diff(noise)]
        wavelet += stop["chiff"]*edged*np.exp(-x/.032)
        amp=stop["gain"]*p**1.55*attack*release
        pan=stop["pan"]*np.pi/2
        direct[onset:end]+= (amp*wavelet)[:,None]*np.array([np.cos(pan),np.sin(pan)])
    # A short, asymmetric reflection field leaves the pedal articulation clear.
    room=direct.copy()
    for delay,gain,cross in [(0.037,.19,True),(.063,.14,False),(.098,.095,True),
                             (.151,.075,False),(.237,.049,True),(.362,.027,False),(.543,.014,True)]:
        d=round(RATE*delay)
        src=direct[:,::-1] if cross else direct
        room[d:]+=gain*src[:-d]
    return room*.85, (grid,load,supply,pressure)


def write_wav(path,data):
    peak=np.max(np.abs(data))
    if not np.isfinite(peak) or peak>=1:
        raise ValueError(f"unsafe output peak {peak}, reduce the stop gains")
    with wave.open(str(path),"wb") as handle:
        handle.setparams((2,2,RATE,0,"NONE","not compressed"))
        handle.writeframes(np.rint(data*32767).astype("<i2").tobytes())


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("output",type=Path)
    ap.add_argument("--score",type=Path,default=ROOT/"score.tsv")
    ap.add_argument("--stops",type=Path,default=ROOT/"stops.json")
    ap.add_argument("--seed",type=int,default=641)
    ap.add_argument("--wind",choices=["shared","rigid"],default="shared")
    ap.add_argument("--title",help="title shown on the score and pressure atlas")
    ap.add_argument("--solo",help="listen to a rank while all keys still consume wind")
    args=ap.parse_args()
    try:
        stops=json.loads(args.stops.read_text(encoding="utf-8"))
        if args.solo and args.solo not in stops:
            raise ValueError(f"unknown solo rank {args.solo}")
        notes,bars,duration=read_score(args.score,stops)
        data, curves=render(notes,bars,duration,stops,args.seed,args.wind,args.solo)
        args.output.mkdir(parents=True,exist_ok=True)
        write_wav(args.output/"intake.wav",data)
        grid,load,supply,p=curves
        np.savetxt(args.output/"pressure.csv",np.column_stack(curves)[::10],delimiter=",",fmt="%.6f",
                   header="seconds,open_valve_flow,pump_target,relative_pressure",comments="")
        listing=[]
        for b in bars:
            ns=[n for n in notes if n.bar==b["bar"]]
            listing.append({**b,"ranks":{r:sum(n.rank==r for n in ns) for r in stops}})
        title=args.title or ("Intake" if args.score.resolve()==ROOT/"score.tsv" else args.score.stem)
        (args.output/"registration.json").write_text(json.dumps(dict(seed=args.seed,wind=args.wind,
            solo=args.solo,frames=len(data),rate=RATE,bars=listing,title=title,
            ranks=list(stops),notes=[asdict(n) for n in notes]),indent=2)+"\n")
        draw(args.output)
        print(f"{len(notes)} notes, {len(data)} frames, {duration:.3f}s, peak {abs(data).max():.4f}, pressure {p.min():.4f}–{p.max():.4f}")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        ap.exit(2,f"error: {exc}\n")


if __name__=="__main__":
    main()
