"""Decode delivery files and exercise ffplay's SDL audio sink for real excerpts."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from render import load_scores, RATE, SCORES


def check_file(job):
    path,seconds,offset=job
    info=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","a:0",
                    "-show_entries","stream=channels,sample_rate","-of","json",str(path)]))["streams"][0]
    assert info=={"channels":2,"sample_rate":str(RATE)},info
    data=subprocess.check_output(["ffmpeg","-v","error","-i",str(path),"-f","s16le","-"])
    pcm=np.frombuffer(data,dtype="<i2").reshape(-1,2).astype(float)/32768
    assert len(pcm)==round(seconds*RATE)
    peak=np.max(np.abs(pcm))
    rms=np.sqrt((pcm**2).mean(axis=0))
    side=np.sqrt(np.mean((pcm[:,0]-pcm[:,1])**2))/2
    assert peak<.9999 and rms.min()>.001 and side>.001
    with tempfile.TemporaryDirectory() as temp:
        capture=Path(temp)/"capture.raw"
        env={**os.environ,"SDL_AUDIODRIVER":"disk","SDL_DISKAUDIOFILE":str(capture)}
        subprocess.run(["ffplay","-loglevel","error","-nostats","-nodisp","-autoexit","-ss",
                        str(offset),"-t","2.5",str(path)],env=env,check=True,
                       stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,timeout=15)
        playback=np.fromfile(capture,dtype="<i2").reshape(-1,2)
        assert len(playback)>=2*RATE and np.any(playback[:,0]!=playback[:,1])
        level=np.sqrt(np.mean((playback.astype(float)/32768)**2,axis=0))
        assert level.min()>.001
    return (f"{path.stem:26s} {len(pcm):7d} fr peak={peak:.4f} L/R RMS={rms[0]:.4f}/{rms[1]:.4f} "
            f"side={side:.4f}; ffplay @{offset:g}s -> {len(playback)} fr RMS={level[0]:.4f}/{level[1]:.4f}")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--edition",type=Path,default=Path(__file__).resolve().with_name("listen"))
    args=parser.parse_args()
    jobs=[]
    for p,offset in zip(load_scores(SCORES),(.5,8,13)):
        for label in ("mix","direct","returns"):
            path=args.edition/(p['slug']+'.mp3') if label=="mix" else args.edition/"studies"/f"{p['slug']}-{label}.mp3"
            jobs.append((path,p["duration"],offset))
    with ThreadPoolExecutor(max_workers=3) as pool:
        for line in pool.map(check_file,jobs):
            print(line)
