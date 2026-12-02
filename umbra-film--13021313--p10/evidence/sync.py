"""Measure cue-frequency energy in decoded PCM on the two frame-locked roof contacts."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from motion import impact_frame
from render import ROOT, read_score


def mono(path):
    raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(path),'-vn','-ac','1',
                                 '-ar','44100','-f','f32le','-'])
    return np.frombuffer(raw,dtype='<f4')


def band_rms(data,t,freq):
    # 100 ms Hann aperture, integrating bins within 18 Hz of the four membrane modes.
    block=data[round(t*44100):round(t*44100)+4410]
    taper=np.hanning(len(block))
    spec=np.fft.rfft(block*taper)
    hz=np.fft.rfftfreq(len(block),1/44100)
    bins=np.any([abs(hz-freq*q)<=18 for q in (1,1.63,2.79,4.12)],axis=0)
    power=2*np.sum(abs(spec[bins])**2)/(len(block)*np.sum(taper**2))
    return round(float(10*np.log10(max(power,1e-12))),2)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--movie',type=Path,default=ROOT/'film/under-one-red-roof.mp4')
    ap.add_argument('--v2',type=Path)
    args=ap.parse_args()
    audio=mono(args.movie)
    prev=mono(args.v2) if args.v2 else None
    score=read_score(ROOT/'score.json')
    offset=0
    for shot in score['shots']:
        if shot['id'] in ('shelter','return'):
            frame=offset+impact_frame(shot,score['fps'])
            t=frame/score['fps']
            f=216 if shot['id']=='shelter' else 171
            row={'shot':shot['id'],'frame_zero_based':frame,'seconds':t,
                 'mode_band_dBFS':band_rms(audio,t,f)}
            if prev is not None:
                row['v2_same_window_dBFS']=band_rms(prev,t,f)
            print(json.dumps(row))
        offset+=round(shot['seconds']*score['fps'])
