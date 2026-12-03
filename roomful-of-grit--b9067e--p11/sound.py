"""Original foley, synthesized in stereo from a score. No audio samples."""
import wave
import numpy as np
from scipy.signal import butter, sosfilt

RATE=24000

def brush_duration(score,index,start):
    if index==len(score['brushes'])-1:
        return score['brush_release']-start
    return (.48,.61,.42)[index%3]

def audio(score,seed,mute_cloth=False):
    rng=np.random.default_rng(seed)
    out=np.zeros((round(score['seconds']*RATE),2))
    def noise(t,low,high):
        return sosfilt(butter(3,(low,high),btype='bandpass',fs=RATE,output='sos'),rng.normal(size=len(t)))
    def add(at,a,pan):
        n=round(at*RATE)
        pan=np.asarray(pan)
        end=min(len(out),n+len(a))
        out[n:end,0]+=(a*np.sqrt((1-pan)/2))[:end-n]
        out[n:end,1]+=(a*np.sqrt((1+pan)/2))[:end-n]
    def clock(d):
        return np.arange(round(d*RATE))/RATE
    t=clock(score['seconds'])
    for ch in range(2):
        out[:,ch]=.025*noise(t,85,380)+.009*np.sin(2*np.pi*(78+ch*.13)*t)
    for i,at in enumerate(score['brushes']):
        dur=brush_duration(score,i,at)
        t=clock(dur)
        envelope=np.sin(np.pi*t/dur)**1.7
        if i==len(score['brushes'])-1:
            # A short, damped release leaves the abrasion under the first wood knock.
            envelope=np.minimum(1,t/.14)**1.4*np.minimum(1,(dur-t)/.018)**1.25
        a=(.78*noise(t,620,4120)+.15*noise(t,120,380))*envelope*(.68+.32*np.sin(2*np.pi*(13*t+9*t*t))**2)
        if not mute_cloth:
            add(at,a,np.linspace(-.56,.16,len(t))*(1 if i%2 else -1))
    for i,at in enumerate(score['footsteps']):
        t=clock(.42)
        a=np.exp(-t*15)*(.40*np.sin(2*np.pi*(52*t+9*(1-np.exp(-t*9))))+.46*noise(t,80,590))
        add(at,a,-.22+i*.18)
    for at in (8.29,13.87,22.76):
        t=clock(.56)
        a=sum(k*np.sin(2*np.pi*f*t)*np.exp(-t*r) for f,k,r in [(2087,.12,9),(2862,.075,13),(3800,.027,20)])
        add(at,a,.35)
    # The latch marks the end of the cloth rhythm; only air and two birds remain.
    at=score['door']
    t=clock(.78)
    a=.51*np.exp(-t*19)*np.sin(2*np.pi*(82*t+1.8*(1-np.exp(-t*20))))+.80*np.exp(-t*44)*noise(t,250,3600)
    add(at,a,.53)
    add(at+.12,.4*a,-.13)
    for at,f,pan in [(25.85,1470,-.74),(26.07,1820,-.70),(27.41,1190,-.38),(28.66,1530,-.55)]:
        t=clock(.23)
        add(at,.055*np.sin(2*np.pi*(f*t+1400*t*t))*np.sin(np.pi*t/.23)**2,pan)
    out*=np.minimum(1,np.arange(len(out))/RATE/.3)[:,None]
    out*=np.minimum(1,np.arange(len(out))[::-1]/RATE/.65)[:,None]
    return np.asarray(np.clip(out,-.97,.97)*32767,dtype='<i2')

def write_wav(path, samples):
    with wave.open(str(path),'wb') as w:
        w.setparams((2,2,RATE,0,'NONE','not compressed'))
        w.writeframes(samples.tobytes())
