"""Write a stereo rehearsal recording. Melody and metronome occupy separate channels."""
from array import array
from math import exp, pi, sin
import sys
import wave

from model import sounding

RATE = 16000


def write_wav(path, score, events, shift):
    beat = 60 / score["tempo"]
    meter = score["beats_per_bar"]
    sample_at = lambda tick: round(tick * beat * RATE / 2)
    with wave.open(str(path), "wb") as wav:
        wav.setparams((2, 2, RATE, 0, "NONE", "not compressed"))
        def emit(first, last, pitch=None):
            length = last - first
            hz = 440 * 2**((pitch + shift - 69)/12) if pitch is not None else 0
            output = array("h")
            for i in range(length):
                absolute = first + i
                beat_no = int(absolute / (beat*RATE) + 0.5)
                rel = (absolute - round(beat_no*beat*RATE))/RATE
                click = 0
                if 0 <= rel < 0.035:
                    click = (8200 if beat_no % meter == 0 else 5200) * exp(-rel*140) * sin(
                        2*pi*(1600 if beat_no % meter == 0 else 1100)*rel)
                tone = 0
                if hz:
                    phase = 2*pi*hz*i/RATE
                    envelope = min(1, i/(RATE*.016), (length-1-i)/(RATE*.035))
                    tone = 10800 * envelope * (sin(phase)+0.075*sin(2*phase))
                output.extend((round(tone), round(click)))
            if sys.byteorder == "big":
                output.byteswap()
            wav.writeframesraw(output.tobytes())
        lead = meter*2
        emit(0, sample_at(lead))
        for ev in sounding(events):
            emit(sample_at(ev.start+lead), sample_at(ev.start+ev.length+lead), ev.pitch)
