#!/usr/bin/python3
"""Inspect decoded presentation frames from a supplied release, independent of the animation renderer."""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import subprocess as sp
import sys

ROOT=Path(__file__).resolve().parents[1]


def inspect(movie,edit):
    shots=json.loads(edit.read_text())
    start=0; spans=[]
    for shot in shots:
        end=start+shot['frames']
        if shot['drawing']=='portrait':spans.append((start,end))
        start=end
    if len(spans)!=3 or any(b-a!=32 for a,b in spans):
        raise ValueError('three 32-frame portraits required in the edit')
    probe=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(movie)]))
    video=next(x for x in probe['streams'] if x['codec_type']=='video')
    args=['ffmpeg','-v','error','-threads','1','-i',str(movie),'-map','0:v:0','-pix_fmt','rgb24','-f','framehash','-hash','sha256','-']
    rows=sp.check_output(args,text=True).splitlines()
    data=list(csv.reader(x for x in rows if not x.startswith('#')))
    hashes=[r[-1].strip() for r in data]
    if len(hashes)!=start:raise ValueError(f'expected {start} frames, decoded {len(hashes)}')
    clips=[hashes[a:b] for a,b in spans]
    mismatch=[i for i,h in enumerate(zip(*clips)) if len(set(h))!=1]
    context=[(hashes[a-1],hashes[b]) for a,b in spans]
    cadence=(video['r_frame_rate']=='16/1' and [int(r[2]) for r in data]==list(range(start)))
    ok=(not mismatch and len(set(clips[0]))>=8 and len(set(c[0] for c in context))==3 and
        len(set(c[1] for c in context))==3 and cadence and (video['width'],video['height'])==(800,450))
    report={'pass':ok,'frames':start,'fps':video['r_frame_rate'],'continuous_presentation_timestamps':cadence,
            'size':[video['width'],video['height']],'duration_seconds':start/16,
            'audio_streams':sum(s['codec_type']=='audio' for s in probe['streams']),'spans_half_open':spans,
            'unique_decoded_poses':len(set(clips[0])),'mismatch_local_frames':mismatch,
            'surrounding_rgb_sha256':context,'portrait_rgb_sha256':clips}
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('movie',type=Path,nargs='?',default=ROOT/'film/three-nods.mp4')
    p.add_argument('--edit',type=Path,default=ROOT/'edit.json')
    args=p.parse_args()
    try:
        report=inspect(args.movie,args.edit)
        print(json.dumps(report,indent=2))
        sys.exit(0 if report['pass'] else 1)
    except (ValueError,KeyError,StopIteration,OSError,sp.SubprocessError) as e:p.exit(2,f'verify: {e}\n')
