"""Render The Singing Fence. Run python render.py --help for options."""
import argparse
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import wave

import numpy as np
from scatter import arrivals, deposit, EAR_GAP, RATE

SCORES = Path(__file__).resolve().with_name("score")
VOICES = ("heel", "knuckle", "pin", "husk")


def numeric(values):
    return all(type(x) in (float, int) and math.isfinite(x) for x in values)


def load_scores(path):
    files = [path] if path.is_file() else sorted(path.glob("*.json"))
    if not files:
        raise ValueError("score must name a JSON file or a directory of scores")
    pieces = []
    for file in files:
        try:
            piece = json.loads(file.read_text(encoding="utf-8"))
            validate(piece)
        except (TypeError, ValueError, KeyError, OverflowError) as exc:
            raise ValueError(f"{file.name}: {exc}") from exc
        pieces.append(piece)
    if len(set(p['slug'] for p in pieces)) != len(pieces):
        raise ValueError("movement slugs must be unique")
    return pieces


def validate(p):
    if not isinstance(p, dict) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", p["slug"]):
        raise ValueError("slug must contain lowercase letters, numbers and hyphens")
    if any(not isinstance(p[k], str) or not p[k].strip() for k in ["title", "subtitle"]):
        raise ValueError("title and subtitle need text")
    dur = p["duration"]
    if not numeric([dur]) or not 0 < dur <= 180:
        raise ValueError("duration must be between zero (exclusive) and 180 s")
    if not p["rows"]:
        raise ValueError("supply at least one row")
    for x,y,step,count in p["rows"]:
        if not numeric([x,y,step]) or step<=0 or type(count) is not int or count<=0:
            raise ValueError("row needs x, y, positive spacing and integer post count")
    if sum(r[3] for r in p["rows"])>1024:
        raise ValueError("score exceeds 1024 scatterers")
    path = p["path"]
    if len(path)<2 or any(len(v)!=5 or not numeric(v) for v in path):
        raise ValueError("each route cue needs time and four finite coordinates")
    times = [v[0] for v in path]
    if times[0]!=0 or times[-1]!=dur or any(b<=a for a,b in zip(times,times[1:])):
        raise ValueError("route must span 0 to duration with strictly increasing times")
    if not p["hits"]:
        raise ValueError("supply at least one strike")
    for time, voice, strength in p["hits"]:
        if not numeric([time,strength]) or not 0<=time<dur or voice not in VOICES or not 0<strength<=1:
            raise ValueError("invalid strike time, voice or strength")
    if not p["guide"] or any(not numeric([t]) or not 0<=t<=dur or not isinstance(s,str) for t,s in p["guide"]):
        raise ValueError("guide needs [time, instruction] cues")


def posts(piece):
    return [(x+i*step, y) for x,y,step,count in piece["rows"] for i in range(count)]


def actors(piece, when):
    path = np.array(piece["path"])
    sx, sy, lx, ly = [np.interp(when,path[:,0],path[:,i]) for i in range(1,5)]
    return (sx,sy), [(lx-EAR_GAP/2,ly),(lx+EAR_GAP/2,ly)]


def impact(voice, number):
    """Synthesize one strike. No sampled instruments or borrowed recordings."""
    length = {"knuckle":.033, "heel":.100, "pin":.013, "husk":.053}[voice]
    t = np.arange(round(RATE*length))/RATE
    rng = np.random.default_rng(903+number)
    noise = rng.uniform(-1,1,len(t))
    if voice=="heel":
        phase = 2*np.pi*(70*t+0.82*(1-np.exp(-t/.014)))
        y = .62*np.sin(phase)*np.exp(-t/.020)+noise*np.exp(-t/.0018)*.6
    elif voice=="knuckle":
        y = noise*np.exp(-t/.0014)+.34*np.sin(2*np.pi*892*t)*np.exp(-t/.006)
    elif voice=="pin":
        y = .95*np.exp(-t/.00025)+.5*noise*np.exp(-t/.00095)
    else:
        env = sum(a*np.exp(-np.maximum(t-at,0)/.0019)*(t>=at)
                  for at,a in [(0,.9),(.006,.72),(.014,.48),(.021,.33)])
        y = noise*env
    y -= y.sum()/len(y)
    y[-100:] *= np.linspace(1,0,100)
    return y/np.max(np.abs(y))


def render(piece):
    size = round(piece["duration"]*RATE)
    dry, wet = (np.zeros((size,2)) for _ in range(2))
    row = posts(piece)
    for n,(when,voice,strength) in enumerate(piece["hits"]):
        hit = impact(voice,n)*strength
        source, ears = actors(piece,when)
        for ch,ear in enumerate(ears):
            direct, reflections = arrivals(source,ear,row)
            t,gain = direct
            deposit(dry[:,ch],hit,(when+t)*RATE,gain)
            # A low shoe impact throws less high-frequency energy at the row.
            send = .12 if voice=="heel" else .50
            for t,gain in reflections:
                deposit(wet[:,ch],hit,(when+t)*RATE,gain*send)
    mix = dry+wet
    peak = max(np.max(np.abs(x)) for x in (dry,wet,mix))
    if peak<=0 or not np.isfinite(peak):
        raise ValueError("silent or unrepresentable score")
    gain = .83/peak
    return [(name,np.rint(x*gain*32767).astype("<i2"))
            for name,x in (("mix",mix),("direct",dry),("returns",wet))]


def export(folder,p,name,audio,fmt):
    dest = folder if name=="mix" else folder/"studies"
    dest.mkdir(exist_ok=True)
    filename = p["slug"] if name=="mix" else f"{p['slug']}-{name}"
    path = dest/f"{filename}.{fmt}"
    if fmt=="wav":
        with wave.open(str(path),"wb") as out:
            out.setparams((2,2,RATE,0,"NONE","not compressed"))
            out.writeframes(audio.tobytes())
    else:
        subprocess.run(["ffmpeg","-loglevel","error","-nostdin","-f","s16le","-ar",str(RATE),
                        "-ac","2","-i","pipe:0","-c:a","libmp3lame","-b:a","160k",
                        "-metadata","album=The Singing Fence","-metadata",
                        f"title={p['title']} — {name}",str(path)],
                       input=audio.tobytes(),check=True)
    rms = np.sqrt(np.mean((audio.astype(float)/32767)**2,axis=0))
    print(f"{filename:<26} {len(audio)/RATE:5.1f}s   RMS L/R {rms[0]:.5f} {rms[1]:.5f}")


def publish(pieces,target,fmt):
    if os.path.lexists(target):
        raise ValueError("output exists; choose a fresh output directory")
    target.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent,prefix=".fence-") as stage:
        folder = Path(stage)/"edition"
        folder.mkdir()
        for p in pieces:
            for name,audio in render(p):
                export(folder,p,name,audio,fmt)
        if os.path.lexists(target):
            raise ValueError("output appeared during render; choose another destination")
        folder.rename(target)


def main():
    parser = argparse.ArgumentParser(description="Render an original fence score to stereo files.")
    parser.add_argument("--score",default=SCORES,type=Path,help="one JSON score or directory (default: all three)")
    parser.add_argument("--format",choices=["wav","mp3"],default="wav",help="lossless WAV or listening MP3")
    parser.add_argument("--out",type=Path,required=True,help="new directory for the mix and level-matched studies")
    args = parser.parse_args()
    try:
        if args.format=="mp3" and not shutil.which("ffmpeg"):
            raise ValueError("MP3 export requires FFmpeg with libmp3lame")
        publish(load_scores(args.score),args.out,args.format)
    except (ValueError,OSError,subprocess.CalledProcessError) as exc:
        parser.exit(2,f"render: {exc}\n")


if __name__=="__main__":
    main()
