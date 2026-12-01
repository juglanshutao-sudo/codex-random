"""Original field, calls and felted string score. No recorded samples."""
import math
import wave
import numpy as np

RATE = 44100


def synthesize(shots, path):
    total = sum(round(s['seconds']*RATE) for s in shots)
    mix = np.zeros((total,2))
    offset = 0
    for shot in shots:
        count = round(shot['seconds']*RATE)
        t=np.arange(count)/RATE
        seed = sum((i+1)*ord(c) for i,c in enumerate(shot['id']))
        rng=np.random.default_rng(seed)
        block=np.zeros((count,2))
        fade = np.minimum(np.clip(t/.2,0,1),np.clip((count/RATE-t)/.23,0,1))
        for side in range(2):
            # Slow filtered air, rain hiss, far-off harmonics.
            breeze = np.interp(t, np.arange(-1,shot['seconds']+1,.012), rng.normal(0,1,len(np.arange(-1,shot['seconds']+1,.012))))
            noise = rng.normal(0,1,count)
            hiss={'spring':.023,'summer':.005,'autumn':.012,'winter':.003}[shot['season']]
            if shot['id']=='shelter':
                hiss = hiss*(1-.69*np.clip((t-.8)/1.7,0,1))
            block[:,side]+=breeze*(.038+.014*np.sin(t*2.1+side*.4))+noise*hiss
            if shot['id']=='ride':
                block[:,side]+=.009*np.sin(2*np.pi*t*2750+1.4*np.sin(2*np.pi*t*31))*(.5+.5*np.sin(t*17+side))**4

        def put(start, signal, pan):
            a=round(start*RATE)
            if a>=count: return
            n=min(len(signal),count-a)
            angles=(math.cos(pan*math.pi/2), math.sin(pan*math.pi/2))
            for side in range(2):
                block[a:a+n,side]+=signal[:n]*angles[side]

        for onset,note in shot['notes']:
            f=440*2**((note-69)/12)
            tt=np.arange(round(2.7*RATE))/RATE
            sig = sum((1/j**1.6)*np.sin(2*np.pi*f*j*(1+j*.0004)*tt)*np.exp(-tt*(1.3+j*.45)) for j in range(1,5))
            sig *= .19*(1-np.exp(-tt*43))
            put(onset,sig,.41)
            put(onset+.088,sig*.19,.78)
        for onset in shot['calls']:
            for delta,base in ((0,1560),(.15,2030)):
                tt=np.arange(round(.17*RATE))/RATE
                phase=2*np.pi*(base*tt+480*tt**2+49*(1-np.cos(tt*38)))
                sig=.105*np.sin(phase)*np.sin(np.pi*tt/.17)**1.7
                put(onset+delta,sig,.64)
        if shot['season']=='spring':
            for onset in np.arange(.1,shot['seconds'],.137):
                tt=np.arange(1800)/RATE
                put(onset,.033*np.sin(tt*2*np.pi*rng.uniform(450,950))*np.exp(-tt*124),rng.uniform(.15,.85))
        if shot['id'] in ('leave','return'):
            start,end=(shot['seconds']*.35,shot['seconds']*.9) if shot['id']=='leave' else (0,shot['seconds']*.55)
            for onset in np.arange(start,end,2*np.pi/14):
                tt=np.arange(round(.13*RATE))/RATE
                flutter=rng.normal(0,1,len(tt))
                sig=np.convolve(flutter,np.ones(14)/14,mode='same')*np.sin(np.pi*tt/.13)**2*.19
                put(onset,sig,.4+.33*np.clip((onset-start)/(end-start),0,1))
        mix[offset:offset+count] = block*fade[:,None]
        offset+=count
    pcm=np.int16(np.clip(mix*2,-.97,.97)*32767)
    with wave.open(str(path),'wb') as w:
        w.setparams((2,2,RATE,0,'NONE','not compressed'))
        w.writeframes(pcm.astype('<i2').tobytes())
