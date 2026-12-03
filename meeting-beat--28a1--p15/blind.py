"""Prepare two equal excerpts and a moved-stem falsification; reveal key separately."""
import argparse
import json
import math
import wave
from pathlib import Path
import numpy as np

def read(path):
    with wave.open(str(path),'rb') as w:
        return w.getframerate(),np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,w.getnchannels())

def write(path,a,rate):
    with wave.open(str(path),'wb') as w:
        w.setparams((a.shape[1],2,rate,0,'NONE',''))
        w.writeframes(np.rint(a).astype('<i2').tobytes())

def build(folder,theme,out):
    out.mkdir(parents=True,exist_ok=False)
    score=json.loads(theme.read_text())
    rate,original=read(folder/'mix.wav')
    offset=round(rate*.058)
    mix=np.zeros(original.shape)
    for v in score['voices']:
        _,s=read(folder/(v['id']+'.wav'))
        if v['id']=='C':
            s=np.concatenate((np.zeros((offset,1),dtype=np.int16),s[:-offset]))
            write(out/'C-shifted.wav',s,rate)
        angle=(v['pan']+1)*math.pi/4
        mix+=s*np.array([math.cos(angle),math.sin(angle)])
    start,end=round(rate*2.8),round(rate*5.6)
    for name,source in [('fern',mix),('slate',original)]:
        clip=source[start:end].astype(float)
        # Identical short edge fades remove crop clicks without rescaling levels.
        fade=max(1,rate//100)
        clip[:fade]*=np.linspace(0,1,fade)[:,None]
        clip[-fade:]*=np.linspace(1,0,fade)[:,None]
        write(out/(name+'.wav'),clip,rate)
    key=dict(original='slate.wav',shifted='fern.wav',shift_voice='C',delay_samples=offset,
             sample_rate=rate,excerpt_frame_range=[start,end],relative_convergence_s=1.2)
    (out/'answer.json').write_text(json.dumps(key,indent=2)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for a in ['middle','theme','out']:p.add_argument(a,type=Path)
    args=p.parse_args()
    build(args.middle,args.theme,args.out)
