"""Write a format-0 SMF file using exact integer tick positions."""
from fractions import Fraction as F
from math import lcm
from itertools import chain, repeat
import struct
from notation import ScoreError


def vlq(n):
    if not 0 <= n <= 0x0fffffff:
        raise ScoreError("MIDI delta exceeds four-byte limit")
    parts = [n & 127]
    while n >= 128:
        n >>= 7
        parts.append((n & 127)|128)
    return bytes(reversed(parts))


def midi(score):
    notes = [n for bar in score.bars for n in bar]
    quantum = 1
    for n in notes:
        quantum = lcm(quantum,(4*n.duration).denominator)
        if quantum > 32767:
            raise ScoreError(f"{n.location}: durations need more than 32767 MIDI ticks per quarter")
    ppqn = quantum * max(1,480//quantum)
    tempo = round(F(60_000_000)/(score.pulse*4*score.bpm))
    beats, unit = score.meter
    clock = 36 if unit==8 and beats%3==0 and beats>3 else max(1,96//unit)
    track = bytearray(b"\0\xff\x51\x03" + tempo.to_bytes(3,"big"))
    track += bytes((0,255,88,4,beats,unit.bit_length()-1,clock,8))
    track += bytes((0,192,78)) # General MIDI Whistle, zero-based program number.
    pending = 0
    for n in chain.from_iterable(repeat(notes,score.passes)):
        ticks = int(4*n.duration*ppqn)
        if n.pitch is None:
            pending += ticks
        else:
            sounding = n.pitch+12
            track += vlq(pending)+bytes((144,sounding,84))
            track += vlq(ticks)+bytes((128,sounding,0))
            pending = 0
    track += vlq(pending)+b"\xff\x2f\0"
    return b"MThd"+struct.pack(">IHHH",6,0,1,ppqn)+b"MTrk"+struct.pack(">I",len(track))+track
