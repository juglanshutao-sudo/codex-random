"""Splice five aligned excerpts directly from delivered PCM and export the cue sheet."""
import argparse
import csv
from fractions import Fraction as F
from pathlib import Path
import numpy as np
from blind import read,write

CASES=[
    ('middle',2,'偶然齐奏'),
    ('middle',4,'主题中段'),
    ('middle',8,'原入场的末音'),
    ('end',8,'改入场的末音'),
    ('switch',7,'换速后的末音')
]


def build(demos,out):
    out.mkdir(parents=True,exist_ok=False)
    clips=[]
    cues=[]
    cursor=0
    sample_rate=None
    for i,(case,center,label) in enumerate(CASES):
        rate,mix=read(demos/case/'mix.wav')
        if sample_rate is None:
            sample_rate=rate
        if rate!=sample_rate:
            raise ValueError('样带采样率不一致')
        pre=rate
        post=rate*9//10
        start=center*rate-pre
        end=center*rate+post
        clip=mix[start:end].astype(float)
        if len(clip)!=pre+post:
            raise ValueError('源片长度不足')
        fade=rate//100
        clip[:fade]*=np.linspace(0,1,fade)[:,None]
        clip[-fade:]*=np.linspace(1,0,fade)[:,None]
        with (demos/case/'events.csv').open() as f:
            rows=list(csv.DictReader(f))
        hits=[r['voice']+'/'+r['note'] for r in rows if F(r['on_s'])==center]
        cues.append(dict(index=i+1,condition=label,source=case,source_time_s=center,
                         excerpt_start_frame=cursor,cue_frame=cursor+pre,
                         cue_time_s=str(F(cursor+pre,rate)),onsets_at_cue=' '.join(hits)))
        clips.append(clip)
        cursor+=len(clip)
        if i+1<len(CASES):
            spacer=np.zeros((rate//2,2))
            clips.append(spacer)
            cursor+=len(spacer)
    write(out/'comparison.wav',np.concatenate(clips),sample_rate)
    with (out/'cues.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(cues[0]))
        w.writeheader()
        w.writerows(cues)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('demo',type=Path)
    p.add_argument('out',type=Path)
    a=p.parse_args()
    build(a.demo,a.out)
