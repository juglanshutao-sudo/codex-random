"""Render aligned mono previews, supporting chromatic original notes."""
from array import array
from math import sin, exp, pi
import sys
import wave


def synth(path, notes, timing, end):
    rate = 11025
    step = 60 / (timing["bpm"]*timing["ticks_per_beat"])
    tail = .55
    data = array('f',[0])*int((end*step+tail+.05)*rate+1)
    voices = {}
    for tick, pitch in notes:
        if pitch not in voices:
            octave = int(pitch[-1])
            semis = {"C":0,"D":2,"E":4,"F":5,"G":7,"A":9,"B":11}[pitch[0]]
            semis += (pitch[1:-1]=="#")-(pitch[1:-1]=="b")
            hz = 440*2**(((octave+1)*12+semis-69)/12)
            wavelet = array('f')
            for i in range(int(tail*rate)):
                t = i/rate
                tone = sum(sin(2*pi*hz*k*t)*gain*exp(-damp*t)
                           for k,gain,damp in ((1,.75,7),(2,.20,10),(3,.05,15)) if hz*k < rate/2)
                wavelet.append(tone*min(1.,t/.003))
            voices[pitch] = wavelet
        start = round(tick*step*rate)
        for i, value in enumerate(voices[pitch], start):
            data[i] += value
    pcm = array('h',(round(32760*v/(1+abs(v))) for v in data))
    if sys.byteorder!="little":
        pcm.byteswap()
    with wave.open(str(path),"wb") as f:
        f.setparams((1,2,rate,0,"NONE","not compressed"))
        f.writeframes(pcm.tobytes())
