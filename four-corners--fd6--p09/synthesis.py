"""Band-limited additive practice tones, sample-accurate cue placement and MIDI."""
import math
import struct
import wave
import numpy as np
from music import ENTRIES, KEYS, PARTS, midi

RATE = 22050
# The four instruments get stable stereo positions and gently different spectra.
TIMBRES = {
    'treble': (-0.55, (1, .26, .16, .04, .03), .84),
    'alto': (.48, (1, .42, .12, .10, .035), .84),
    'tenor': (.10, (1, .30, .25, .08, .045), 1),
    'bass': (-.16, (1, .60, .28, .11, .06), 1),
}


def render(bars, key, bpm, part, start, end, cues):
    tick = RATE * 30 / bpm
    pre = 8 if cues else 0
    frames = round((pre + 8 * (end - start + 1)) * tick)
    mix = np.zeros((frames, 2), dtype=float)
    wanted = PARTS if part == 'square' else (part,)
    for voice in wanted:
        pan, spectrum, weight = TIMBRES[voice]
        stereo = np.array([math.sqrt((1-pan)/2), math.sqrt((1+pan)/2)])
        for index in range(start-1, end):
            for degree, length, onset in bars[index][voice]:
                if degree is None:
                    continue
                pos = pre + (index-start+1)*8 + onset
                a, b = round(pos*tick), round((pos+length)*tick)
                t = np.arange(b-a)/RATE
                freq = 440 * 2**((midi(degree, key)-69)/12)
                signal = sum(w*np.sin(2*np.pi*freq*i*t) for i, w in enumerate(spectrum, 1)
                             if freq*i < RATE/2)
                attack = np.minimum(t/.024, 1)
                release = np.clip((t[-1] - t - .012)/.073, 0, 1)
                breath = .83 + .17 * np.exp(-2.7*t)
                mix[a:b] += (signal*attack*release*breath*weight)[:, None]*stereo
    if cues:
        # One preparatory bar. Hear the first sounding pitch for this excerpt.
        next_notes = [n.degree for bar in bars[start-1:end] for n in
                      bar['tenor' if part == 'square' else part] if n.degree is not None]
        ref = midi(next_notes[0], key) if next_notes else KEYS[key][0]
        t = np.arange(round(1.5*tick))/RATE
        bell = np.sin(2*np.pi*440*2**((ref-69)/12)*t)
        env = np.minimum(1,t/.015)*np.minimum(1,(t[-1]-t)/.03)
        mix[:len(t)] += (.48*bell*env)[:, None]
        clicks = {2, 4, 6}
        if part != 'square' and start < ENTRIES[part] <= end:
            entry = pre + (ENTRIES[part]-start)*8
            clicks.update(range(entry-8, entry, 2))
        for p in clicks:
            a = round(p*tick)
            t = np.arange(round(.052*RATE))/RATE
            tap = .61*np.exp(-t*93)*np.sin(2*np.pi*1160*t)
            mix[a:a+len(t)] += tap[:, None]
    peak = float(np.max(np.abs(mix)))
    if peak:
        mix *= .86 / peak
    return np.round(mix*32767).astype('<i2')


def write_wave(path, pcm):
    with wave.open(str(path), 'wb') as fp:
        fp.setparams((2, 2, RATE, 0, 'NONE', 'not compressed'))
        fp.writeframes(pcm.tobytes())


def variable(value):
    result = bytearray([value & 127])
    while value >= 128:
        value >>= 7
        result.insert(0, 128 | (value & 127))
    return result


def write_midi(path, bars, key, bpm, part, start, end):
    ppq = 240
    def track(payload):
        return b'MTrk' + struct.pack('>I', len(payload)) + payload
    conductor = (b'\x00\xff\x51\x03' + round(60_000_000/bpm).to_bytes(3, 'big')
                 + b'\x00\xff\x58\x04\x04\x02\x18\x08'
                 + b'\x00\xff\x59\x02' + struct.pack('bb', KEYS[key][1], 0))
    finish = (end-start+1)*ppq*4
    tracks = [track(conductor + variable(finish) + b'\xff\x2f\x00')]
    wanted = PARTS if part == 'square' else (part,)
    for voice in wanted:
        ch = PARTS.index(voice)
        name = voice.capitalize().encode()
        data = bytearray(b'\x00\xff\x03' + bytes([len(name)]) + name)
        data += bytes([0, 0xc0+ch, 52])
        cursor = 0
        for index in range(start-1, end):
            for degree, length, onset in bars[index][voice]:
                if degree is None:
                    continue
                at = ((index-start+1)*8+onset)*ppq//2
                pitch = midi(degree, key)
                data += variable(at-cursor) + bytes([0x90+ch, pitch, 88])
                duration = length*ppq//2
                data += variable(duration) + bytes([0x80+ch, pitch, 0])
                cursor = at+duration
        tracks.append(track(data + variable(finish-cursor) + b'\xff\x2f\x00'))
    path.write_bytes(b'MThd' + struct.pack('>IHHH', 6, 1, len(tracks), ppq) + b''.join(tracks))
