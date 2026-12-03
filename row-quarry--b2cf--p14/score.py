"""A two-part performance, with a source coordinate for every attack."""
from array import array
import math
from pathlib import Path
import re
import struct
import sys
import wave

from solver import form, integer

PPQ = 480
RATE = 22050
PARTS = ("upper", "lower")
RANGES = ((65, 88), (43, 66))
PROGRAMS = (11, 71)


def label_parts(label):
    if not isinstance(label, str):
        raise ValueError("form label must be text, e.g. RI8")
    m = re.fullmatch(r"(RI|R|I|P)(1[01]|[0-9])", label)
    if not m:
        raise ValueError(f"unknown form {label!r}; expected P, I, R or RI followed by 0..11")
    return m[1], int(m[2])


def validate_sections(sections):
    if not isinstance(sections, list) or not 1 <= len(sections) <= 8:
        raise ValueError("sections must contain 1..8 phrases")
    for s in sections:
        if not isinstance(s, dict) or set(s) != {"upper","lower","rhythm","entry"}:
            raise ValueError("each section needs upper, lower, rhythm and entry")
        for part in PARTS:
            label_parts(s[part])
        pulse = s["rhythm"]
        if not isinstance(pulse, list) or not 1 <= len(pulse) <= 12:
            raise ValueError("rhythm must contain 1..12 sixteenth-note counts")
        for value in pulse:
            integer(value, 1, 8, "rhythm")
        integer(s["entry"], 0, 16, "lower entry (sixteenths)")


def arrange(spec, row):
    validate_sections(spec["sections"])
    bpm = integer(spec["bpm"], 40, 240, "bpm")
    notes = []
    sections = []
    previous = [77,55]
    bar = 4*PPQ
    start = 0
    for number, s in enumerate(spec["sections"], 1):
        ends = []
        for ch, part in enumerate(PARTS):
            kind, anchor = label_parts(s[part])
            seq = form(row, kind, anchor)
            rhythm = s["rhythm"] if ch == 0 else list(reversed(s["rhythm"]))
            tick = start + ch * s["entry"] * PPQ//4
            for i, pc in enumerate(seq):
                lo, hi = RANGES[ch]
                center = (lo + hi) / 2
                midi = min(range(lo+(pc-lo)%12, hi+1, 12),
                           key=lambda pitch: (abs(pitch-previous[ch]), abs(pitch-center), pitch))
                previous[ch] = midi
                pulse = rhythm[i % len(rhythm)] * PPQ//4
                duration = pulse * (78 if ch == 0 else 90)//100
                velocity = 68 + (14 if i%4==0 else 0) + (12-i if ch else i)
                notes.append(dict(section=number, part=part, form=s[part], order=i+1,
                                  source_position=12-i if "R" in kind else i+1,
                                  pc=pc, midi=midi, tick=tick, duration=duration, velocity=velocity))
                tick += pulse
            ends.append(tick)
        sections.append(dict(number=number, start_tick=start, upper=s["upper"], lower=s["lower"]))
        start = (max(ends)+bar-1)//bar*bar
    return dict(title=spec["title"], row=row, ppq=PPQ, tempo_us=round(60000000/bpm),
                sample_rate=RATE, sections=sections, notes=notes)


def variable(value):
    chunks = [value & 127]
    while value >= 128:
        value >>= 7
        chunks.append((value & 127) | 128)
    return bytes(reversed(chunks))


def midi_track(events):
    track = bytearray()
    last = 0
    for tick, data in sorted(events, key=lambda e: e[0]):
        track.extend(variable(tick-last) + data)
        last = tick
    track.extend(b"\x00\xff\x2f\x00")
    return b"MTrk" + struct.pack(">I", len(track)) + track


def meta(kind, data):
    return bytes([255, kind]) + variable(len(data)) + data


def write_midi(path, score):
    tracks = [midi_track([(0,meta(3,score["title"].encode("utf8"))),
                          (0,meta(0x51,score["tempo_us"].to_bytes(3,"big"))),
                          (0,meta(0x58,bytes((4,2,24,8))))] +
                         [(s["start_tick"],meta(6, f'{s["upper"]} / {s["lower"]}'.encode()))
                          for s in score["sections"]])]
    for ch, part in enumerate(PARTS):
        events = [(0,meta(3,part.encode())), (0,bytes((192+ch, PROGRAMS[ch]))),
                  (0,bytes((176+ch,10,(31,96)[ch])))]
        for n in score["notes"]:
            if n["part"] == part:
                events.append((n["tick"], bytes((144+ch,n["midi"],n["velocity"]))))
                events.append((n["tick"]+n["duration"], bytes((128+ch,n["midi"],0))))
        tracks.append(midi_track(events))
    Path(path).write_bytes(struct.pack(">4sIHHH", b"MThd", 6, 1, 3, PPQ) + b"".join(tracks))


def frame(tick, score):
    return round(tick*score["tempo_us"]*score["sample_rate"]/(1000000*score["ppq"]))


def write_wave(path, score):
    rate = score["sample_rate"]
    total = frame(max(n["tick"]+n["duration"] for n in score["notes"]),score) + rate//4
    stems = [array("h",[0])*total for _ in PARTS]
    for n in score["notes"]:
        ch = PARTS.index(n["part"])
        stem = stems[ch]
        start = frame(n["tick"], score)
        end = frame(n["tick"]+n["duration"], score)
        step = math.tau * 440 * 2**((n["midi"]-69)/12) / rate
        gain = 19800 * n["velocity"]/100
        for i in range(end-start):
            sec = i/rate
            release = min(1,(end-start-i-1)/(rate*0.029))
            phase = step*i
            if ch == 0:
                envelope = min(1,sec/0.004)*math.exp(-4.8*sec)
                tone = math.sin(phase) + 0.18*math.exp(-10*sec)*math.sin(3*phase)
            else:
                envelope = min(1,sec/0.026)*(0.80 + 0.20*math.exp(-3*sec))
                tone = math.sin(phase)+0.16*math.sin(2*phase)+0.09*math.sin(3*phase)
            stem[start+i] = round(gain*envelope*release*tone)
    with wave.open(str(path),"wb") as sink:
        sink.setparams((2,2,rate,0,"NONE","not compressed"))
        for start in range(0,total,8192):
            stereo = array("h")
            for a,b in zip(stems[0][start:start+8192], stems[1][start:start+8192]):
                stereo.extend((round(.75*a+.25*b), round(.25*a+.75*b)))
            if sys.byteorder != "little":
                stereo.byteswap()
            sink.writeframesraw(stereo.tobytes())
