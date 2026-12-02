"""Compose the original mono PCM study 'Graphite pulse' (no external recordings)."""
import math
import struct
import wave
from pathlib import Path

rate = 6000
duration = 25.41
def sample(t):
    # Three dry clusters fall between quiet passages on opposite sides of a rotation.
    tone = .045 * math.sin(math.tau*(52*t + .4*math.sin(1.1*t)))
    for start, loud, freq in [(3.1,.4,93), (5.4,.8,72), (9.7,.97,87), (11.18,.83,55),
                             (16.05,.5,66), (19.7,.9,91), (21.06,.82,74)]:
        d=t-start
        if 0 <= d < 1.25:
            a = (1-math.exp(-30*d))*math.exp(-2.7*d)
            tone += loud*a*(.76*math.sin(math.tau*(freq*d+4*d*d))
                             + .24*math.sin(math.tau*(2.02*freq*d)))
    return round(max(-1,min(.9999,tone))*32768)
def make(path):
    with wave.open(str(path),'wb') as w:
        w.setparams((1,2,rate,0,'NONE','PCM'))
        vals = [sample(i/rate) for i in range(round(rate*duration))]
        w.writeframes(struct.pack(f"<{len(vals)}h",*vals))
if __name__ == '__main__':
    make(Path(__file__).with_name('graphite-pulse.wav'))
