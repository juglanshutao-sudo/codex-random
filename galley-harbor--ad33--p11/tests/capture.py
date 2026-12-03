"""Play V0 A/B and V1 stereo through SDL; correlate its disk-device output with WAV."""
import argparse
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
from scipy.signal import correlate

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from foley import RATE, read_wav

ROOT=Path(__file__).resolve().parents[1]


def play(job,directory):
    name,path,offset,length=job
    raw=directory/(name+".raw")
    env={**os.environ,"SDL_AUDIODRIVER":"disk","SDL_DISKAUDIOFILE":str(raw),"SDL_DISKAUDIODELAY":"10"}
    cmd=["ffplay","-hide_banner","-loglevel","info","-autoexit","-nodisp","-nostats","-ss",str(offset),"-t",str(length),str(path)]
    run=subprocess.run(cmd,cwd=ROOT,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,check=True)
    actual=np.fromfile(raw,dtype="<i2")
    expect=read_wav(ROOT/path)[round(offset*RATE):round((offset+length)*RATE)]
    if expect.ndim==1:
        expect=expect[:,None]
    actual=actual.reshape(-1,expect.shape[1])
    begin=RATE//2
    ref=expect[begin:begin+RATE,0].astype("float64")
    candidate=actual[:RATE*4,0].astype("float64")
    alignment=int(np.argmax(correlate(candidate,ref,mode="valid",method="fft")))-begin
    a=max(0,alignment)
    b=max(0,-alignment)
    frames=min(len(actual)-a,len(expect)-b)
    f=actual[a:a+frames].astype("int32")
    err=f-expect[b:b+frames].astype("int32")
    report={"id":name,"file":str(path),"seconds_requested":length,"offset_s":offset,
            "channels":expect.shape[1],"output_frames":len(actual),"start_shift_samples":alignment,
            "compared_frames":frames,"pcm_max_error":int(np.abs(err).max()),
            "pcm_equal_fraction":float(np.mean(err==0)),"capture_sha256":hashlib.sha256(actual.tobytes()).hexdigest(),
            "output_device":"SDL disk","ffplay_log":run.stdout.decode(errors="replace").replace(str(raw),name+".raw").splitlines()}
    if frames<(length-.3)*RATE or report["pcm_equal_fraction"]<.995:
        raise ValueError(report)
    return report


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    jobs=[("trial-a",Path("evidence/v0/A.wav"),0,20),("trial-b",Path("evidence/v0/B.wav"),0,20),
          ("stereo-ending",Path("audio/duet.wav"),163,9)]
    args.out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.out.parent) as temp, concurrent.futures.ThreadPoolExecutor(3) as pool:
        results=list(pool.map(lambda job:play(job,Path(temp).resolve()),jobs))
    args.out.write_text(json.dumps(results,ensure_ascii=False,indent=2)+"\n")
    for item in results:
        print(item["id"],item["compared_frames"],item["pcm_equal_fraction"])
