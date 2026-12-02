"""A common integer clock drives a General MIDI file and a split-channel practice mix."""
from array import array
from functools import lru_cache
from math import cos, exp, pi
from random import Random
from struct import pack
import sys
import wave

PPQ = 480
TICKS_PER_UNIT = PPQ // 8  # The score's smallest unit is a 32nd.
SAMPLE_RATE = 22050
DRUMS = (39, 37, 60)  # Hand clap, side stick, high bongo on GM channel 10.
CLICK, ACCENT = 76, 77


def practice_bars(score):
    """Yield one count-in and all measures. Hits are (offset, length, key, lane)."""
    for number in range(len(score.bars)+1):
        hits = [(tick, min(score.group, 2), ACCENT if tick == 0 else CLICK, 0)
                for tick in range(0,score.total,score.group)]
        if number:
            for lane,events in enumerate(score.bars[number-1],1):
                hits.extend((ev.tick, ev.length, DRUMS[lane-1], lane) for ev in events if not ev.rest)
        yield number,hits


def tempo_us(score):
    return round(60_000_000/(score.tempo or 96))


def varlen(value):
    groups = [value & 127]
    while value>=128:
        value >>= 7
        groups.append(128 | (value & 127))
    return bytes(reversed(groups))


def meta(kind,payload):
    return bytes((255,kind))+varlen(len(payload))+payload


def track(name,events,end):
    data = bytearray(b'\x00'+meta(3,name.encode('utf-8')))
    previous = 0
    for tick,message in sorted(events,key=lambda item:item[0]):
        data += varlen(tick-previous)+message
        previous=tick
    data += varlen(end-previous)+b'\xff\x2f\x00'
    return b'MTrk'+pack('>I',len(data))+data


def write_midi(score,stream):
    num,den = map(int,score.meter.split('/'))
    conductor = [(0,meta(0x51,tempo_us(score).to_bytes(3,'big'))),
                 (0,meta(0x58,bytes((num,den.bit_length()-1,score.group*3,8))))]
    lanes = [[] for _ in range(len(score.voices)+1)]
    length = score.total*TICKS_PER_UNIT
    end = (len(score.bars)+1)*length
    for number,hits in practice_bars(score):
        title = f'M{number:02}' if number else 'Count-in'
        conductor.append((number*length,meta(6,title.encode('ascii'))))
        for offset,duration,key,lane in hits:
            start=number*length+offset*TICKS_PER_UNIT
            strength = 94 if lane or key==ACCENT else 70
            lanes[lane].extend(((start,bytes((0x99,key,strength))),
                                (start+duration*TICKS_PER_UNIT,bytes((0x89,key,0)))))
    stream.write(b'MThd'+pack('>IHHH',6,1,len(lanes)+1,PPQ))
    stream.write(track(score.title,conductor,end))
    for name,events in zip(['Click',*score.voices],lanes):
        stream.write(track(name,events,end))


@lru_cache(maxsize=5)
def sound(key):
    """Short, original transients. No instrument samples are loaded or bundled."""
    noise = Random(103)
    values = array('h')
    for i in range(round(SAMPLE_RATE*.145)):
        t = i/SAMPLE_RATE
        if key==39:
            pulse = exp(-41*t) * (.52+.48*cos(2*pi*63*t))
            value = pulse * (noise.random()*2-1)
        elif key==37:
            value = exp(-57*t) * (.60*cos(2*pi*1070*t)+.4*cos(2*pi*1690*t))
        elif key==60:
            value = exp(-32*t) * cos(2*pi*(270*t+.64*(1-exp(-28*t))))
        else:
            frequency = 1650 if key==ACCENT else 1120
            value = exp(-70*t) * cos(2*pi*frequency*t) * (1 if key==ACCENT else .65)
        values.append(round(value*7000))
    return values


def write_wav(score,stream):
    # Round absolute instants once. Rounding every note can accumulate drift.
    micros = tempo_us(score)
    denominator = 8_000_000
    def frame(unit):
        return (unit*SAMPLE_RATE*micros + denominator//2)//denominator
    frames = frame((len(score.bars)+1)*score.total)
    if frames*4+36 > 0xffffffff:
        raise ValueError('rehearsal exceeds the 4 GiB WAV limit; export MIDI or split the score')
    with wave.open(stream,'wb') as wav:
        wav.setparams((2,2,SAMPLE_RATE,frames,'NONE','not compressed'))
        for number,hits in practice_bars(score):
            first=number*score.total
            origin=frame(first)
            count=frame(first+score.total)-origin
            audio=array('h',[0])*(2*count)
            for tick,duration,key,lane in hits:
                start=frame(first+tick)-origin
                stop=frame(first+tick+duration)-origin
                channel=0 if lane else 1
                transient=sound(key)
                for i in range(min(len(transient),stop-start)):
                    audio[2*(start+i)+channel] += transient[i]
            if sys.byteorder!='little':
                audio.byteswap()
            wav.writeframesraw(audio.tobytes())
