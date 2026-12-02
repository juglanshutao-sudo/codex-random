"""Render three rooted 22-EDO/JI major triads, then list their frequencies."""
import argparse
import math
import struct
import wave
from fractions import Fraction as F
from grid import HERE, experiment, read_palette, monzo, dot

def render(path):
    n = 22
    rows = experiment(n,2,F(81,80),read_palette(HERE/'intervals.csv'))['methods']
    triads = [('pure',[220,275,330])]
    for m in rows[1:]:
        triads.append((m['method'],[220*2**(dot(m['val'],monzo(r))/n)
                                    for r in (F(1),F(5,4),F(3,2))]))
    rate=12000
    with wave.open(str(path),'wb') as audio:
        audio.setparams((1,2,rate,0,'NONE','not compressed'))
        for label,hz in triads:
            print(label, ' '.join(f'{h:.3f} Hz' for h in hz))
            samples=bytearray()
            for i in range(rate*2):
                t=i/rate
                env=max(0,min(1,t/.03,(1.8-t)/.18))
                sample=sum(math.sin(2*math.pi*h*t)+.20*math.sin(4*math.pi*h*t) for h in hz)
                samples.extend(struct.pack('<h',round(6800*env*sample)))
            audio.writeframes(samples)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output')
    render(parser.parse_args().output)
