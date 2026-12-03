"""Place three chapter-local, sample-matched listening triplets on one reel."""
import argparse
import csv
import wave
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parent

def read(path):
    with wave.open(str(path),'rb') as w:
        return np.frombuffer(w.readframes(w.getnframes()),'<i2').copy(),w.getframerate()

def write(path,frames,rate):
    with wave.open(str(path),'wb') as w:
        w.setparams((1,2,rate,0,'NONE','not compressed'))
        w.writeframes(frames.astype('<i2').tobytes())

def edge_trim(clip,rate):
    # Smooth audition-loop boundaries without modifying the internal splice.
    clip=clip.astype(float)
    n=round(.015*rate)
    edge=np.sin(np.linspace(0,np.pi/2,n))**2
    clip[:n]*=edge; clip[-n:]*=edge[::-1]
    return np.rint(clip).astype('<i2')

def build(folder):
    names=('02-unbroken','03-silent-gaps','01-missing-strand')
    tracks=[read(folder/(n+'.wav')) for n in names]
    sr=tracks[0][1]
    cues=[('Needle',1.68,3.26),('Shuttle',12.89,14.42),('Selvedge',27.90,29.16)]
    rendered=[]; rows=[]; pos=0
    for i,(chapter,start,stop) in enumerate(cues):
        a,b=round(start*sr),round(stop*sr)
        for j,(pcm,rate) in enumerate(tracks):
            if sr!=rate:raise ValueError('Source clocks disagree')
            if rendered:
                silence=np.zeros(round((.72 if j==0 else .31)*sr),dtype='<i2')
                rendered.append(silence);pos+=len(silence)
            clip=edge_trim(pcm[a:b],sr)
            rendered.append(clip)
            rows.append([chapter,names[j],a,b,pos,pos+len(clip),round(pos/sr,3),round((pos+len(clip))/sr,3)])
            pos+=len(clip)
    write(folder/'quick-comparison.wav',np.concatenate(rendered),sr)
    with (folder/'quick-cues.csv').open('w',newline='') as f:
        wr=csv.writer(f,lineterminator='\n')
        wr.writerow(['chapter','take','source_first','source_stop','reel_first','reel_stop','reel_s','reel_end_s'])
        wr.writerows(rows)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=ROOT/'release')
    build(p.parse_args().out)
