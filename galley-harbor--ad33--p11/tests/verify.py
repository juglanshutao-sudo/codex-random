"""Re-read the exported sound. Compare PCM, fail on shifted anchors, inspect exceptional inputs."""
import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HERE/"src"))
from foley import RATE,read_wav,write_wav
from render import load_inputs


def decode(path):
    cmd=["ffmpeg","-v","error","-i",str(path),"-f","s16le","-c:a","pcm_s16le","pipe:1"]
    return np.frombuffer(subprocess.check_output(cmd),dtype="<i2")


def check(condition,why):
    if not condition:
        raise ValueError(why)


def rms(x):
    return float(np.sqrt(np.mean(x.astype("float64")**2)))


def db(x):
    return round(20*np.log10(max(1e-12,x)),3)


def check_audio(project,score_file):
    media=project/"audio"
    meta=json.loads((media/"anchors.json").read_text())
    score=json.loads(score_file.read_text())
    check(len(meta)==6 and [(m["id"],m["at"]) for m in meta]==[(m["id"],m["at"]) for m in score["anchors"]],"performance score mismatch")
    duet=read_wav(media/"duet.wav")
    check(len(duet)==round(score["seconds"]*RATE),"score length")
    dry=decode(media/"stems/shared.flac").astype("int32")
    check(duet.shape==(len(dry),2),"stereo length")
    mono=read_wav(media/"mono.wav")
    check(np.array_equal(mono,np.rint(duet.mean(axis=1))),"mono sum")
    check(np.array_equal(duet.reshape(-1),decode(media/"duet.wav")),"WAV decode")
    clean=np.zeros(len(dry),dtype="int32")
    seen=[]
    for a in meta:
        raw=read_wav(media/"source"/(a["id"]+".wav"))
        start=a["start_frame"];end=start+len(raw)
        check(start==round(a["at"]*RATE) and len(raw)==a["sample_count"],"anchor time")
        check(hashlib.sha256(raw.tobytes()).hexdigest()==a["pcm_sha256"],"source hash")
        check(np.array_equal(dry[start:end],raw),"shared source")
        clean[start:end]=raw
        seen.append({"id":a["id"],"start_frame":start,"length":len(raw),"sha256":a["pcm_sha256"]})
    check(np.array_equal(dry,clean),"shared stem has extra samples")
    metrics={}
    for i,name in enumerate(["harbor","galley"]):
        solo=read_wav(media/(name+".wav"))
        check(np.array_equal(duet[:,i],solo),"channel mismatch")
        context=decode(media/"stems"/(name+"-context.flac")).astype("int32")
        residual=solo.astype("int32")-context
        check(np.array_equal(residual,dry),"stem reconstruction")
        metrics[name]={"sample_peak_dBFS":db(np.abs(solo.astype("int32")).max()/32768),
                       "rms_dBFS":db(rms(solo)/32768),"max_reconstruction_error":int(np.abs(residual-dry).max())}
        for a in seen:
            sl=slice(a["start_frame"],a["start_frame"]+a["length"])
            bg=rms(context[sl])
            a[name+"_dry_over_context_db"]=db(rms(dry[sl])/bg) if bg else None
    l,r=duet[:,0],duet[:,1]
    return {"frames":len(duet),"seconds":len(duet)/RATE,"rate_hz":RATE,"channels":2,
            "metrics":metrics,"mono_rms_dBFS":db(rms(mono)/32768),
            "channel_correlation":round(float(np.corrcoef(l,r)[0,1]),5),"anchors":seen}


def invalid_inputs():
    raw=json.loads((HERE/"scores/performance.json").read_text())
    cases={}
    with tempfile.TemporaryDirectory() as temp:
        base=Path(temp)
        sources=base/"source";sources.mkdir()
        original=HERE/"audio/source"
        for p in original.glob("*.wav"):
            (sources/p.name).write_bytes(p.read_bytes())
        def test(name,fn):
            try:fn()
            except (ValueError,FileNotFoundError) as e:
                cases[name]=str(e).replace(str(base),"<temp>")
            else:raise AssertionError("invalid input accepted: "+name)
        for name,change in [
            ("overlap",lambda s:s["anchors"][1].update(at=18.01)),
            ("unknown_gesture",lambda s:s["galley"][0].__setitem__(1,"misc")),
            ("negative_time",lambda s:s["harbor"][0].__setitem__(0,-1)),
            ("outside_duration",lambda s:s["harbor"][-1].__setitem__(2,22)),
            ("source_path",lambda s:s["anchors"][0].update(id="../x"))]:
            data=json.loads(json.dumps(raw));change(data)
            p=base/"bad.json";p.write_text(json.dumps(data))
            test(name,lambda:load_inputs(p,sources))
        p=base/"ok.json";p.write_text(json.dumps(raw))
        sample=sources/"01-braid.wav";raw_samples=read_wav(sample)
        sample.unlink();test("missing_source",lambda:load_inputs(p,sources))
        write_wav(sample,np.zeros(1024,dtype="<i2"));test("silent_source",lambda:load_inputs(p,sources))
        write_wav(sample,np.column_stack([raw_samples,raw_samples]));test("stereo_source",lambda:load_inputs(p,sources))
        write_wav(sample,raw_samples);sample.write_bytes(sample.read_bytes()[:-1024])
        test("truncated_pcm",lambda:load_inputs(p,sources))
    return cases


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--project",type=Path,default=HERE)
    p.add_argument("--out",type=Path);p.add_argument("--score",type=Path,default=HERE/"scores/performance.json");a=p.parse_args()
    summary=check_audio(a.project,a.score)
    summary["rejected_inputs"]=invalid_inputs()
    txt=json.dumps(summary,indent=2,ensure_ascii=False)+"\n"
    if a.out:a.out.write_text(txt)
    print(txt)
