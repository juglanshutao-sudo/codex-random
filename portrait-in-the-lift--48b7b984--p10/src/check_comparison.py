"""Independently check the time map and the decoded three-panel display against the feature."""
import argparse
import csv
import json
from pathlib import Path
import subprocess as sp
import numpy as np

root=Path(__file__).resolve().parents[1]


def stream(path,scale,width,height):
    cmd=['ffmpeg','-v','error','-threads','1','-i',str(path),'-map','0:v:0']
    if scale:cmd+=['-vf',f'scale={width}:{height}:flags=lanczos']
    proc=sp.Popen(cmd+['-pix_fmt','rgb24','-f','rawvideo','-'],stdout=sp.PIPE)
    size=width*height*3
    try:
        while True:
            data=proc.stdout.read(size)
            if not data:break
            if len(data)!=size:raise ValueError('short raw frame')
            yield np.frombuffer(data,dtype=np.uint8).reshape(height,width,3)
    finally:
        proc.stdout.close()
        if proc.wait():raise RuntimeError('decoding failed')


def run(base,edit):
    shots=json.loads(edit.read_text())
    starts=np.cumsum([0]+[s['frames'] for s in shots]).tolist()
    indices=[i for i,s in enumerate(shots) if s['drawing']=='portrait']
    pre=max(shots[i-1]['frames'] for i in indices)
    post=max(shots[i+1]['frames'] for i in indices)
    with (base/'film/compare-map.csv').open() as f:
        mapping=[[None if v=='' else int(v) for v in row] for row in list(csv.reader(f))[1:]]
    assert len(mapping)==pre+32+post
    needed=set()
    for k,row in enumerate(mapping):
        assert row[0]==k
        for c,i in enumerate(indices):
            source=starts[i]+k-pre
            expected=source if starts[i-1]<=source<starts[i+2] else None
            assert row[c+1]==expected
            if expected is not None:needed.add(expected)
    release={i:frame for i,frame in enumerate(stream(base/'film/three-nods.mp4',True,320,180)) if i in needed}
    maxerr=0; active=0; count=0
    for k,im in enumerate(stream(base/'film/three-cuts.mp4',False,976,216)):
        count+=1
        for c,source in enumerate(mapping[k][1:]):
            if source is None:continue
            x=4+c*326
            error=np.abs(im[4:184,x:x+320].astype(np.int16)-release[source]).mean()
            maxerr=max(float(error),maxerr)
            active+=1
    assert count==len(mapping) and maxerr<5
    return {'frames':count,'fps':16,'active_panel_frames_compared':active,
            'max_mean_absolute_RGB_error_0_to_255':round(maxerr,4),'threshold':5,
            'time_map_exact':True,'complete_adjacent_shots':True,'pass':True}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=root)
    p.add_argument('--edit',type=Path,default=root/'edit.json')
    args=p.parse_args();print(json.dumps(run(args.out,args.edit),indent=2))
