"""An original additive-synthesis listening preview of the emitted MIDI tracks."""
from array import array
from functools import lru_cache
from math import pi, sin
import sys
import wave
from verify_midi import decode

SAMPLE_RATE = 16000
PARTIALS = ((1, .30, .12), (1, .20, .18), (1, .40, .14), (1, .28, .08))


@lru_cache(maxsize=128)
def cycle(voice, pitch):
    freq = 440 * 2 ** ((pitch - 69) / 12)
    # One band-limited wavetable per voice. The oscillator phase is fractional.
    table = tuple(sum(w * sin(2*pi*(h+1)*i/1024)
                      for h, w in enumerate(PARTIALS[voice]) if (h+1)*freq < SAMPLE_RATE/2)
                  for i in range(1024))
    return table, 1024 * freq / SAMPLE_RATE


def render(midi, dest):
    micros, parts = decode(midi)
    frames_per_tick = SAMPLE_RATE * micros / (1_000_000 * 480)
    end_tick = max(start + length for _, notes in parts for start, _, length in notes)
    if end_tick * frames_per_tick > SAMPLE_RATE * 600:
        raise ValueError("audio preview is limited to ten minutes; shorten the score or omit --audio")
    with wave.open(str(dest), "wb") as wav:
        wav.setparams((1, 2, SAMPLE_RATE, 0, "NONE", "not compressed"))
        for group in zip(*(notes for _, notes in parts), strict=True):
            start, _, duration = group[0]
            size = round((start + duration) * frames_per_tick) - round(start * frames_per_tick)
            mixed = [0.] * size
            for voice, (_, pitch, _) in enumerate(group):
                table, step = cycle(voice, pitch)
                for i in range(size):
                    mixed[i] += table[int(step * i) % len(table)]
            # Short fades keep adjacent rearticulated notes click-free.
            pcm = array("h", (round(value * 4800 * min(1., i/160, (size-i-1)/320))
                              for i, value in enumerate(mixed)))
            if sys.byteorder != "little":
                pcm.byteswap()
            wav.writeframes(pcm.tobytes())
