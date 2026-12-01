"""Render the original two instrument reels and gesture score for After Closing."""
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

RATE = 24000


def save(path, samples):
    wavfile.write(path,RATE,np.rint(32767*samples).astype('<i2'))


def strike(t,f,power):
    ratios = (1, 2.71, 4.15, 6.33)
    amplitudes = (1,.38,.2,.095)
    release = (3.2,5.8,8.7,15)
    body = sum(a*np.sin(2*np.pi*f*r*t)*np.exp(-d*t)
               for r,a,d in zip(ratios,amplitudes,release))
    return power * (1-np.exp(-280*t)) * body


def spindle(t,f,power):
    flutter = .28*np.sin(2*np.pi*4.7*t)
    phase = 2*np.pi*f*t+flutter
    buzz = np.sin(phase)+.45*np.sin(2*phase)+.22*np.sin(3*phase)+.11*np.sin(5*phase)
    envelope = (1-np.exp(-32*t))*np.exp(-2.4*t)*(1+.13*np.sin(2*np.pi*17*t))
    return power * buzz * envelope


def add(buffer, at, samples):
    start = round(at*RATE)
    count = min(len(samples),len(buffer)-start)
    if count > 0:
        buffer[start:start+count] += samples[:count]


def compose(directory):
    directory = Path(directory)
    directory.mkdir(exist_ok=True)
    rng = np.random.default_rng(701)
    notes = (0,7,3,10,5,12,2,8)
    for name,base,voice in [('spindle',98.,spindle),('tines',392.,strike)]:
        reel = np.zeros(round(6.2*RATE))
        for i,step in enumerate(notes):
            t = np.arange(round(.64*RATE))/RATE
            tone = voice(t,base*2**(step/12),.26+.04*(i%3))
            tone[-480:] *= np.linspace(1,0,480)
            add(reel,.1+.74*i,tone)
        save(directory/f'{name}.wav',reel)
    # Four measures of 7 subdivisions. Low pulses are joined by bright
    # signals and then paper-like, filtered-noise gestures. The last measure
    # brings the three gestures together. All target oscillators are distinct
    # from the two corpus instruments.
    unit = .41
    target = np.zeros(round(12.9*RATE))
    part = [
        [(0,'low',0,.62),(2,'low',3,.32),(3.5,'low',7,.49),(5,'air',0,.42),(6,'low',3,.30)],
        [(0,'high',0,.58),(1.5,'high',7,.32),(2.5,'high',3,.40),(4,'air',0,.60),(6,'high',12,.28)],
        [(0,'air',0,.35),(1,'air',0,.19),(1.75,'air',0,.19),(2.5,'air',0,.55),(4.5,'low',5,.66),(6,'high',5,.25)],
        [(0,'high',7,.59),(1,'low',0,.56),(2.5,'air',0,.37),(3.5,'high',3,.40),(5,'low',0,.90)]
    ]
    for bar, events in enumerate(part):
        for off,kind,note,duration in events:
            t=np.arange(round(duration*RATE))/RATE
            envelope = np.sin(np.pi*np.arange(len(t))/(len(t)-1))**.7
            if kind == 'air':
                wave=sosfilt(butter(2,[1200,6000],fs=RATE,btype='bandpass',output='sos'),
                             rng.standard_normal(len(t)))
                wave *= (.43+.57*np.sin(2*np.pi*7*t)**2)*.28
            else:
                freq=(105 if kind=='low' else 440)*2**(note/12)
                phase=2*np.pi*freq*t+.19*np.sin(2*np.pi*5*t)
                wave=(.31*np.sin(phase)+.1*np.sin(phase*(2 if kind=='low' else 2.2)))
            add(target,.29+(7*bar+off)*unit, wave*envelope)
    save(directory/'target.wav',target)

if __name__ == '__main__':
    compose(Path('corpus'))
