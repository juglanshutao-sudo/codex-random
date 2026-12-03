"""Decode all 18 FLACs, match to full WAVs and dry sources, and meter delivered PCM."""
import argparse
import json
from pathlib import Path
import sys
import subprocess
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from foley import RATE, read_wav
# This script shares its name with no imported project modules on the src-first path.
from windows import measure


def verify(project):
    media=project/"audio"
    manifest=json.loads((media/"anchors.json").read_text())
    data=json.loads((media/"windows/levels.json").read_text())
    assert len(manifest)==len(data)==6
    full={key:read_wav(media/name) for key,name in [("one","harbor.wav"),("two","galley.wav")]}
    report=[]
    for a,row in zip(manifest,data):
        start=row["start_frame"];end=start+row["frames"]
        offset=row["anchor_offset"];n=a["sample_count"]
        assert start+offset==a["start_frame"] and offset==min(start+offset,4*RATE)
        assert end==min(len(full["one"]),a["start_frame"]+n+4*RATE)
        dry=np.zeros(row["frames"],dtype="<i2")
        dry[offset:offset+n]=read_wav(media/"source"/(a["id"]+".wav"))
        outputs={}
        for key in ["one","two","dry"]:
            parent=full[key][start:end] if key in full else dry
            path=media/"windows"/f'{row["number"]:02d}'/(key+".flac")
            raw=subprocess.check_output(["ffmpeg","-v","error","-i",str(path),"-f","s16le","pipe:1"])
            decoded=np.frombuffer(raw,dtype="<i2")
            gain=row["parts"][key]["gain"]
            diff=np.abs(np.rint(parent.astype("float64")*gain)-decoded)
            assert len(decoded)==row["frames"] and diff.max()<=1
            loud,peak=measure(decoded)
            assert abs(loud-row["target_lufs"])<=.11 and peak<=-1.35,(loud,peak)
            outputs[key]={"lufs":loud,"dbtp":peak,"source_rounding_error_pcm":int(diff.max())}
        report.append({"id":a["id"],"duration_s":row["frames"]/RATE,"anchor_offset_s":offset/RATE,"outputs":outputs})
    return report


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--project",type=Path,default=ROOT);p.add_argument("--out",type=Path,required=True)
    opt=p.parse_args();result=verify(opt.project)
    opt.out.write_text(json.dumps(result,indent=2)+"\n")
    print(f"{len(result)*3} windows verified")
