"""Original procedural guide and performer sheets, both driven by the accepted take."""
import csv
import hashlib
import wave

import numpy as np
from scipy.signal import butter, sosfilt
from printscore import render_pdf

RATE=22050


def make_wave(voice, length, rng):
    n=max(1,int(round(length*RATE)))
    t=np.arange(n)/RATE
    def noise(lo,hi):
        return sosfilt(butter(2,(lo,hi),btype='bandpass',fs=RATE,output='sos'), rng.normal(0,1,n))
    def modes(freqs,amp,decays):
        return sum(a*np.sin(2*np.pi*f*t)*np.exp(-t/d) for f,a,d in zip(freqs,amp,decays))
    if voice=='knock':
        y=modes((94,171,338,723),(.81,.52,.30,.10),(.045,.055,.032,.018))+.39*noise(85,1700)*np.exp(-t/.019)
    elif voice=='bell':
        y=modes((715,1138,1924,2759,3983),(.62,.34,.17,.13,.07),(.41,.31,.24,.18,.13))+.24*noise(1200,7500)*np.exp(-t/.009)
    elif voice=='comb':
        y=np.zeros(n)
        grain=np.arange(int(.084*RATE))/RATE
        for strike in np.linspace(0,min(length*.74,.36),19)**1.12:
            i=int(strike*RATE)
            f=540+690*min(1,strike/.32)
            z=(np.sin(2*np.pi*f*grain)+.32*np.sin(2*np.pi*2.43*f*grain))*np.exp(-grain/.016)
            use=min(len(z),n-i)
            if use>0:
                y[i:i+use]+=z[:use]*(.5+rng.uniform(0,.35))
    elif voice=='rice':
        y=np.zeros(n)
        span=min(.68,length*.83)
        for strike in rng.beta(1.5,2.5,90)*span:
            i=int(strike*RATE)
            m=min(n-i,int(.026*RATE))
            if m<=0:
                continue
            tt=np.arange(m)/RATE
            hz=rng.uniform(970,4000)
            y[i:i+m]+=rng.uniform(.15,1)*np.exp(-tt/.0035)*(np.sin(2*np.pi*hz*tt)+.7*rng.normal(0,1,m))
        y+=.20*noise(420,4200)*np.sin(np.pi*np.minimum(t/span,1))**2
    elif voice=='paper':
        span=min(.45,length*.92)
        env=np.sin(np.pi*np.minimum(t/span,1))**1.4
        snap=sum(np.exp(-np.abs(t-d)/rng.uniform(.002,.011)) for d in rng.uniform(.001,span,15))
        y=noise(620,7100)*(env*.24+snap*1.3)
    else:
        span=min(.49,length*.94)
        y=(noise(230,2800)+.35*noise(1300,6100))*np.sin(np.pi*np.minimum(t/span,1))**1.8
    y*=np.minimum(t/.002,1)*np.minimum(np.maximum(0,length-t)/.012,1)
    # A soft limiter preserves the tails of the resonances.
    return np.tanh(y/(np.quantile(np.abs(y),.99)+.12))


def render_audio(score,rows,dest):
    mix=np.zeros((int(score['length']*RATE/1000),2))
    cues={c['id']:c for c in score['cues']}
    for r in rows:
        c=cues[r['id']]
        p=score['props'][r['prop']]
        seed=int.from_bytes(hashlib.sha256(c['id'].encode()).digest()[:8],'big')
        rng=np.random.default_rng(seed)
        pan=[.30,.50,.70][p['x']]
        stereo=np.sqrt([1-pan,pan])
        for index,offset in enumerate(c['strokes']):
            # A strike can ring across the next strike but is damped when the gesture stops.
            length=min((c['duration']-offset)/1000, {'bell':1.7,'knock':.38,'rice':.81,'comb':.50,'paper':.48,'cloth':.52}[p['voice']])
            y=make_wave(p['voice'],length,rng)
            start=round((r['hit']+offset)*RATE/1000)
            n=min(len(y),len(mix)-start)
            weight=1-.13*index/max(1,len(c['strokes'])-1)
            mix[start:start+n]+=c['gain']*weight*y[:n,None]*stereo
    scale=.87/max(.87,float(np.max(np.abs(mix))))
    with wave.open(str(dest),'wb') as out:
        out.setparams((2,2,RATE,0,'NONE','not compressed'))
        out.writeframes(np.round(mix*scale*32767).astype('<i2').tobytes())


def save_csv(rows,path):
    with open(path,'w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=['id','hand','prop','take','hit','stop','free'])
        writer.writeheader()
        writer.writerows(rows)
