"""Deterministic mono music-box, reed, bass and percussive tones."""
from array import array
import math
import sys
import wave
from fractions import Fraction as F

RATE = 16000


def frame(beat, bpm):
    return round(F(beat)*60*RATE/bpm)


def write_wav(path, result, bpm):
    frames = frame(result['end'],bpm)
    mix = array('d',[0.0])*frames
    for note in result['notes']:
        start = frame(note['at'],bpm)
        stop = frame(note['end'],bpm)
        freq = 440*2**((note['pitch']-69)/12)
        voice = note['voice']
        # Amplitudes are relative. Above-Nyquist partials are omitted.
        params = {'bell':[(1,1.0,3),(2.4,0.36,9),(3.5,0.12,12)],
                  'reed':[(1,0.8,1),(3,0.22,2),(5,0.11,4)],
                  'bass':[(1,1.0,2),(2,0.25,4)],
                  'knock':[(1,0.8,20),(1.52,0.55,35),(2.8,0.22,50)]}
        partials=[(2*math.pi*freq*r,amp,decay) for r,amp,decay in params[voice] if freq*r<RATE/2]
        volume=note['level']/100
        for i in range(stop-start):
            t=i/RATE
            taper=min(1,i/64,(stop-start-1-i)/128)
            mix[start+i] += volume*taper*sum(amp*math.exp(-decay*t)*math.sin(omega*t) for omega,amp,decay in partials)
    peak=max((abs(v) for v in mix),default=0)
    gain=min(0.47,0.94/peak) if peak else 0.47
    samples=array('h',(round(x*gain*32767) for x in mix))
    max_pcm=max((abs(v) for v in samples),default=0)
    if sys.byteorder!='little':
        samples.byteswap()
    with wave.open(str(path),'wb') as out:
        out.setparams((1,2,RATE,frames,'NONE','not compressed'))
        out.writeframes(samples.tobytes())
    return dict(frames=frames,sample_rate=RATE,channels=1,peak_pcm=max_pcm,gain=round(gain,8))
