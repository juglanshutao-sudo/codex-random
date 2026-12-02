"""Standard MIDI File type 0 and a streamed 16-bit mono PCM click stem."""
import csv
import math
from pathlib import Path
import struct
import wave

from score import PPQ, CLOCK, spans

NOTES = (76, 77, 37)
VELOCITIES = (114, 91, 68)


def midi_integer(value):
    buffer = [value & 127]
    value >>= 7
    while value:
        buffer.append(128 | (value & 127))
        value >>= 7
    return bytes(reversed(buffer))


def meta(tag, payload):
    return bytes((255, tag)) + midi_integer(len(payload)) + payload


def midi(score, path):
    events = [(0, meta(3, score["title"].encode()))]
    end = 0
    for span in spans(score):
        events.extend([(span.tick, meta(81, span.tempo_us.to_bytes(3, "big"))),
                       (span.tick, meta(88, bytes((span.numerator, span.denominator.bit_length()-1,
                                                    96 // span.denominator, 8)))),
                       (span.tick, meta(6, span.name.encode()))])
        for tick, _, accent in span.clicks():
            key = NOTES[accent]
            events.extend([(tick, bytes((0x99, key, VELOCITIES[accent]))),
                           (tick + min(span.step // 3, 36), bytes((0x89, key, 0)))])
        end = span.tick + span.ticks
    events.append((end, meta(47, b"")))
    data = bytearray()
    previous = 0
    for tick, message in events:
        data.extend(midi_integer(tick - previous))
        data.extend(message)
        previous = tick
    path.write_bytes(b"MThd" + struct.pack(">IHHH", 6, 0, 1, PPQ) +
                     b"MTrk" + struct.pack(">I", len(data)) + data)


def frame(clock, rate):
    return (clock * rate + CLOCK // 2) // CLOCK


def click_sample(rate, pitch, gain):
    length = rate * 24 // 1000
    out = bytearray()
    for n in range(length):
        t = n / rate
        sound = (math.cos(2*math.pi*pitch*t) + 0.26*math.cos(2*math.pi*pitch*1.6*t))/1.26
        envelope = math.exp(-t*250) * (1 - n / length)**2
        out.extend(struct.pack("<h", round(30000 * gain * envelope * sound)))
    return out


def audio(score, path, rate):
    sounds = [click_sample(rate, pitch, gain) for pitch, gain in ((1475, .9), (1025, .69), (740, .48))]
    zero = bytes(65536)
    with wave.open(str(path), "wb") as out:
        out.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        cursor = 0
        def silence(until):
            nonlocal cursor
            while cursor < until:
                n = min(until-cursor, len(zero)//2)
                out.writeframesraw(zero[:n*2])
                cursor += n
        for span in spans(score):
            step_length = span.step * span.tempo_us
            for _, clock, accent in span.clicks():
                start = frame(clock, rate)
                silence(start)
                # Keep a silent gap even in very fast 32nd-note meters.
                samples = min(len(sounds[accent])//2, max(1, (frame(clock+step_length, rate)-start)*3//5))
                out.writeframesraw(sounds[accent][:samples*2])
                cursor += samples
            silence(frame(span.clock + span.seconds_numerator, rate))


def rows(score, rate):
    for span in spans(score):
        yield {
            "name": span.name, "start_bar": span.bar, "bars": span.bars, "meter": span.part["meter"],
            "groups": "+".join(map(str, span.part["groups"])), "quarter_bpm": span.part["bpm"],
            "density": "units" if span.count_in else span.part["density"], "tick": span.tick,
            "seconds": f"{span.clock/CLOCK:.6f}", "start_frame": frame(span.clock, rate),
            "end_frame_exclusive": frame(span.clock+span.seconds_numerator, rate),
        }


def export(score, folder: Path, rate):
    if not score["sections"]:
        raise ValueError("empty score: add a section before rendering")
    midi(score, folder / "click.mid")
    audio(score, folder / "click.wav", rate)
    data = list(rows(score, rate))
    with (folder / "cues.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=data[0].keys())
        writer.writeheader()
        writer.writerows(data)
    return data[-1]["end_frame_exclusive"]
