"""Disposable V0. Build a 4/4 count-in, one 4/4 bar then two 7/8 bars."""
from fractions import Fraction
import json
import struct
import wave
from array import array

def vlq(number):
    parts = [number & 127]
    number >>= 7
    while number:
        parts.append(128 | (number & 127))
        number >>= 7
    return bytes(reversed(parts))

ppq = 480
rate = 48000
events = []
onsets = []
clock = Fraction()
tick = 0
for label, bars, numerator, denominator, tempo in [('Count',1,4,4,120),('A',1,4,4,120),('B',2,7,8,133)]:
    micros = round(60_000_000 / tempo)
    events += [(tick,b'\xff\x51\x03' + micros.to_bytes(3,'big')),
               (tick,bytes((255,88,4,numerator,denominator.bit_length()-1,24,8)))]
    unit = ppq * 4 // denominator
    for _ in range(bars*numerator):
        onsets.append(round(clock*rate))
        events.extend([(tick,bytes((153,76,100))),(tick+12,bytes((137,76,0)))])
        tick += unit
        clock += Fraction(unit * micros, ppq * 1_000_000)
events.append((tick,b'\xff\x2f\x00'))
payload = bytearray()
previous = 0
for pos, msg in sorted(events, key=lambda event:event[0]):
    payload.extend(vlq(pos-previous) + msg)
    previous = pos
open('probe.mid','wb').write(b'MThd'+struct.pack('>IHHH',6,0,1,ppq)+b'MTrk'+struct.pack('>I',len(payload))+payload)
samples = array('h',[0])*round(clock*rate)
for idx in onsets:
    samples[idx] = 10000
with wave.open('probe.wav','wb') as output:
    output.setparams((1,2,rate,0,'NONE','not compressed'))
    output.writeframes(samples.tobytes())
