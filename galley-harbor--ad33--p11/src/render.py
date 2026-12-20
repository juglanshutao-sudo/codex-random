"""Build lossless audio, three stems, recoverable anchors and player data."""
import argparse
import hashlib
import json
import math
import shutil
import subprocess
import wave
from pathlib import Path

import numpy as np

from foley import RATE, add, integer, make_anchors, read_wav, sound, write_wav

from kitchen import gesture as kitchen_gesture
from windows import make_windows

KITCHEN = {"board","place","rim","ignite","simmer"}

PROJECT = Path(__file__).resolve().parent.parent
SCENES = ("harbor","galley")
GESTURES = set("surf horn gull timber chop chain spoon steps kettle fry pour burner engine room".split()) | KITCHEN


def load_inputs(score_file, source_dir):
    score=json.loads(score_file.read_text())
    if score.get("sample_rate")!=RATE or not 10<=score["seconds"]<=600:
        raise ValueError("score requires 48 kHz and 10–600 seconds")
    anchors=score["anchors"]
    if len(anchors)!=6:
        raise ValueError("exactly six shared anchors required")
    dry={}
    previous_end=0
    for event in anchors:
        key=event["id"]
        if not isinstance(key,str) or not key or any(c not in "0123456789abcdefghijklmnopqrstuvwxyz-" for c in key) or key in dry:
            raise ValueError("invalid or repeated source ID")
        data=read_wav(source_dir/(key+".wav"))
        at=round(event["at"]*RATE)
        if data.ndim!=1 or not len(data) or at<previous_end or at+len(data)>score["seconds"]*RATE:
            raise ValueError(f"invalid anchor timing, order or mono source: {key}")
        if not np.any(data):
            raise ValueError(f"silent source: {key}")
        dry[key]=data
        previous_end=at+len(data)
    for scene in SCENES:
        for at,kind,secs,gain in score[scene]:
            if not all(map(math.isfinite,[at,secs,gain])) or kind not in GESTURES or at<0 or secs<.05 or at+secs>score["seconds"]+1e-8 or not 0<gain<=1:
                raise ValueError(f"invalid {scene} cue: {at} {kind}")
    return score,dry


def bed_for(score,scene,samples):
    size=round(score["seconds"]*RATE)
    bed=np.zeros(size,dtype="float32")
    for i,(at,kind,secs,gain) in enumerate(score[scene]):
        synth=kitchen_gesture if kind in KITCHEN else sound
        direct=synth(kind,secs,f"{scene}/{i}/{kind}")
        add(bed,at,direct,gain)
        # A wide quay wall returns two detached reflections. Tile gives one short slap.
        echoes=[(.137,.13),(.283,.067)] if scene=="harbor" else [(.023,.087)]
        if kind not in ("surf","room","engine","burner"):
            for delay,ratio in echoes:
                add(bed,at+delay,direct,gain*ratio)
    # Balance the near and far scenes while keeping every dry anchor at identical gain.
    bed *= .89 if scene=="harbor" else 1.44
    for item in score["anchors"]:
        at=round(item["at"]*RATE)
        end=at+len(samples[item["id"]])
        left=max(0,at-round(.43*RATE))
        right=min(size,end+round(.72*RATE))
        bed[left:at]*=np.linspace(1,.35,at-left,endpoint=False)
        bed[at:end]*=.35
        bed[end:right]*=np.linspace(.35,1,right-end)
    if np.max(np.abs(bed))>=.95:
        raise ValueError(f"context clips in {scene}")
    return integer(bed)


def flac(path,data):
    args=["ffmpeg","-v","error","-y","-f","s16le","-ar",str(RATE),"-ac","1","-i","pipe:0",
          "-compression_level","8","-map_metadata","-1",str(path)]
    subprocess.run(args,input=data.astype("<i2",copy=False).tobytes(),check=True)


def digest(data):
    return hashlib.sha256(data.astype("<i2",copy=False).tobytes()).hexdigest()


def overview(signal):
    return [round(float(np.sqrt(np.mean((part.astype("float64")/32768)**2))),5)
            for part in np.array_split(signal,500)]


def build(score_file,source_dir,out):
    score,sources=load_inputs(score_file,source_dir)
    media=out/"audio"
    for part in ["source","stems"]:
        (media/part).mkdir(parents=True,exist_ok=True)
    total=round(score["seconds"]*RATE)
    dry=np.zeros(total,dtype="<i2")
    manifest=[]
    for item in score["anchors"]:
        at=round(item["at"]*RATE)
        raw=sources[item["id"]]
        dry[at:at+len(raw)]=raw
        write_wav(media/"source"/(item["id"]+".wav"),raw)
        manifest.append({**item,"start_frame":at,"sample_count":len(raw),"pcm_sha256":digest(raw)})
    flac(media/"stems/shared.flac",dry)
    views={}
    mixes={}
    for scene in SCENES:
        bed=bed_for(score,scene,sources)
        flac(media/"stems"/(scene+"-context.flac"),bed)
        mix=bed.astype("int32")+dry
        if np.max(np.abs(mix))>=32767:
            raise ValueError(f"{scene} overload")
        mixes[scene]=mix.astype("<i2")
        write_wav(media/(scene+".wav"),mixes[scene])
        views[scene]=overview(mixes[scene])
    stereo=np.column_stack([mixes[scene] for scene in SCENES])
    write_wav(media/"duet.wav",stereo)
    mono=np.rint((stereo[:,0].astype("int32")+stereo[:,1])/2).astype("<i2")
    write_wav(media/"mono.wav",mono)
    views["mono"]=overview(mono)
    (media/"anchors.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n")
    data={"seconds":score["seconds"],"anchors":manifest,"acts":score["acts"],"wave":views}
    (out/"score.js").write_text("window.performanceScore="+json.dumps(data,ensure_ascii=False,separators=(",",":"))+";\n")
    make_windows(out,manifest,mixes,dry,flac)
    if out.resolve()!=PROJECT:
        for name in ("index.html", "listen.html", "blind-listen.js", "blind-playback.js"):
            shutil.copyfile(PROJECT/name,out/name)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--score",type=Path,default=PROJECT/"scores/performance.json")
    p.add_argument("--sources",type=Path,default=PROJECT/"audio/source")
    p.add_argument("--create-sources",type=Path,metavar="DIRECTORY",help="synthesize just the six original source WAVs")
    p.add_argument("--out",type=Path,default=PROJECT)
    a=p.parse_args()
    try:
        if a.create_sources:
            for key,src in make_anchors().items():
                write_wav(a.create_sources/(key+".wav"),src)
        else:
            build(a.score,a.sources,a.out)
    except (ValueError,OSError,KeyError,TypeError,EOFError,wave.Error,subprocess.CalledProcessError) as exc:
        p.exit(2,f"render error: {exc}\n")

if __name__=="__main__":
    main()
