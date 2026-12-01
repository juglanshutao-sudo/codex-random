"""Render four small additive instruments to stereo PCM. No samples or soundfonts."""
from array import array
from functools import lru_cache
from math import cos, exp, pi, sin, sqrt, tau, tanh
import sys
import wave

RATE = 32000
BLOCK = 4096
TABLE = 2048
# Partial (harmonic, strength) pairs; attack time, decay rate and sustain floor.
PATCH = {
    "felt": (((1, 1), (2, .36), (3, .19), (5, .08)), .008, 2.9, .15),
    "glass": (((1, 1), (3, .24), (4, .15), (8, .06)), .017, 1.9, .28),
    "reed": (((1, 1), (3, .40), (5, .18), (7, .07)), .048, 2.3, .77),
    "pluck": (((1, 1), (2, .54), (3, .32), (4, .15), (6, .08)), .003, 4.8, .09),
}


@lru_cache(maxsize=512)
def oscillator(patch, pitch):
    frequency = 440 * 2 ** ((pitch - 69) / 12)
    harmonics = [(h, v) for h, v in PATCH[patch][0] if h * frequency < RATE / 2]
    normalization = sum(v for _, v in harmonics) or 1
    table = tuple(sum(v*sin(tau*h*i/TABLE) for h, v in harmonics)/normalization for i in range(TABLE))
    return table, frequency * TABLE / RATE


def render(score, path, *, names=(), from_q=0, to_q=None):
    def frame(q):
        return round(q * score.micros * RATE / 1_000_000)

    to_q = score.end if to_q is None else to_q
    if not 0 <= from_q < to_q <= score.end:
        raise ValueError(f"audition must fit 0 <= from-q < to-q <= {score.end} quarter beats")
    unknown = set(names) - {part.voice.name for part in score.parts}
    if unknown:
        raise ValueError("unknown audition voice: " + ", ".join(sorted(unknown)))
    begin, total = frame(from_q), frame(to_q)
    if (total - begin) * 4 + 36 > 0xffffffff:
        raise ValueError("audio exceeds RIFF/WAV capacity")
    notes = []
    for part in score.parts:
        voice = part.voice
        angle = pi * voice.pan / 254
        gain = (voice.velocity / 127) ** 1.6
        if names and voice.name not in names:
            continue
        for event in part.events:
            if event.pitch is not None and event.start < to_q and event.end > from_q:
                first, last = frame(event.start), frame(event.end)
                if last - first < 3:
                    raise ValueError(f"{voice.name} source {event.source} spans {last-first} audio frames; "
                                     "the preview needs at least three. Use --no-audio to keep exact notation and MIDI.")
                notes.append((first, last, event.pitch, voice.instrument,
                              gain*cos(angle), gain*sin(angle)))
    if total == begin:
        raise ValueError("selected time spans zero audio frames. Use --no-audio to keep exact notation and MIDI.")
    notes.sort()
    active, cursor = [], 0
    level = 1.4 / sqrt(len(score.parts))
    # Keep the block origin aligned with ensemble playback when clipping a held note.
    with wave.open(str(path), "wb") as stream:
        stream.setparams((2, 2, RATE, 0, "NONE", "not compressed"))
        for start in range((begin // BLOCK) * BLOCK, total, BLOCK):
            stop = min(total, start+BLOCK)
            length = stop-start
            left, right = [0.0]*length, [0.0]*length
            active = [n for n in active if n[1] > start]
            while cursor < len(notes) and notes[cursor][0] < stop:
                active.append(notes[cursor])
                cursor += 1
            for onset, off, pitch, patch, lgain, rgain in active:
                table, step = oscillator(patch, pitch)
                _, attack, decay, sustain = PATCH[patch]
                attack = max(1, min(round(attack*RATE), (off-onset)//3))
                release = max(1, min(round(.047*RATE), (off-onset)//3))
                first, last = max(onset, start), min(off, stop)
                elapsed = first-onset
                envelope = (1-sustain)*exp(-decay*elapsed/RATE)
                factor = exp(-decay/RATE)
                for sample in range(first, last):
                    phase = int(elapsed*step) % TABLE
                    value = table[phase] * (envelope+sustain) * min(1, elapsed/attack, (off-sample-1)/release)
                    left[sample-start] += value*lgain
                    right[sample-start] += value*rgain
                    elapsed += 1
                    envelope *= factor
            pcm = array("h")
            for lsample, rsample in zip(left, right):
                pcm.extend((round(30000*tanh(level*lsample)), round(30000*tanh(level*rsample))))
            if sys.byteorder != "little":
                pcm.byteswap()
            skip = max(0, begin - start) * 2
            stream.writeframesraw(pcm[skip:].tobytes())
