"""Drawn sound for Carbon Chorus. All waveforms originate here."""
import wave
import numpy as np
from carbon import DURATION, RATE, Score

SAMPLE_RATE = 24000


def write_track(path,seed):
    rng=np.random.default_rng(seed ^ 0x3842)
    score=Score(seed)
    ticks=np.arange(DURATION*RATE+1)/RATE
    speeds=np.zeros((len(ticks),len(score.pencils)))
    for i in range(speeds.shape[1]):
        prev=None
        for k,t in enumerate(ticks):
            pt=score.point(t,i)
            if pt is not None and prev is not None:
                speeds[k,i]=np.hypot((pt[0]-prev[0])*1.78,pt[1]-prev[1])*RATE
            prev=pt
    t=np.arange(SAMPLE_RATE*DURATION)/SAMPLE_RATE
    def envelope(values):
        return np.interp(t,ticks,np.convolve(values,np.ones(11)/11,"same"))
    lead=envelope(np.minimum(speeds[:,0]*4.8,1.))
    body=envelope(np.minimum(speeds[:,1:-1].mean(axis=1)*2.6,1.))
    reply=envelope(np.minimum(speeds[:,-1]*3.8,1.))
    rub=np.clip((t-16.10)/.16,0,1)*np.clip((19.34-t)/.38,0,1)
    rub*=.40+.60*np.cos((t-16.1)*2.85)**6
    noise=rng.normal(0,1,len(t))
    dust=np.convolve(noise,np.array([.26,.44,.25,-.14,-.37,-.28,-.16]),"same")
    chalk=np.convolve(noise,np.ones(33)/9,"same")
    rough=(.61+.39*np.sin(2*np.pi*(37*t+.52*np.sin(26*t)))**4)
    sound=(.095*lead+.085*reply+.083*body)*dust*rough+.085*rub*chalk
    # Resonances enter as the shafts crowd together. The unfired eraser interval breathes.
    for j,hz in enumerate((73.42,110.,164.81,220.)):
        phase=2*np.pi*hz*t + .31*np.sin(2*np.pi*(.31+j*.07)*t)
        sound+=np.sin(phase)*body**(1+j*.4)*(.060/(1+j*.5))
    # Light attacks when each actual pencil enters, with a close dry decay.
    for i,p in enumerate(score.pencils):
        onset=int(p.entrance*SAMPLE_RATE)
        n=int(.14*SAMPLE_RATE)
        s=np.arange(n)/SAMPLE_RATE
        impulse=np.sin(2*np.pi*(680+11*i)*s)*np.exp(-s*71)
        impulse+=.55*rng.standard_normal(n)*np.exp(-s*170)
        sound[onset:onset+n]+=impulse*(.105 if i in (0,len(score.pencils)-1) else .028)
    sound=np.tanh(sound*1.9)*.87
    pcm=np.rint(sound*32767).astype("<i2")
    with wave.open(str(path),"wb") as f:
        f.setparams((1,2,SAMPLE_RATE,0,"NONE","not compressed"))
        f.writeframes(pcm.tobytes())
