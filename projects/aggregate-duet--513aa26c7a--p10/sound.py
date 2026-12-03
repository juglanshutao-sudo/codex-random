"""Write both voices from one performance table. No sampler or external audio."""
from array import array
import math
import struct
import sys
import wave
from score import PPQ

RATE = 32000

def varlen(number):
    result = [number & 127]
    number >>= 7
    while number:
        result.append((number & 127) | 128)
        number >>= 7
    return bytes(result[::-1])

def track(messages, finish):
    body, cursor = bytearray(), 0
    for tick, message in sorted(messages):
        body.extend(varlen(tick - cursor) + message)
        cursor = tick
    body.extend(varlen(finish - cursor) + b'\xff\x2f\x00')
    return b'MTrk' + struct.pack('>I', len(body)) + body

def midi(path, events, bpm):
    tempo = round(60_000_000 / bpm)
    finish = max(e['slot_end'] for e in events)
    chunks = [track([(0, b'\xff\x51\x03' + tempo.to_bytes(3, 'big'))], finish)]
    for channel, program in enumerate((11, 70)):
        # Place program change before the two note messages at tick zero.
        messages = []
        for e in events:
            if e['channel'] == channel:
                messages.extend([(e['start'], bytes((0x90 + channel, e['pitch'], e['velocity']))),
                                 (e['end'], bytes((0x80 + channel, e['pitch'], 0)))])
        name = (b'Glass', b'Reed')[channel]
        prefix = b'\x00\xff\x03' + varlen(len(name)) + name + bytes((0, 0xc0+channel, program))
        chunk = track(messages, finish)
        chunks.append(b'MTrk' + struct.pack('>I', len(prefix) + len(chunk) - 8) + prefix + chunk[8:])
    path.write_bytes(b'MThd' + struct.pack('>IHHH', 6, 1, 3, PPQ) + b''.join(chunks))

def waveform(path, events, bpm):
    tempo = round(60_000_000 / bpm)
    frame = lambda tick: round(tick * tempo * RATE / (PPQ * 1_000_000))
    limits = []
    with wave.open(str(path), 'wb') as output:
        output.setparams((2, 2, RATE, 0, 'NONE', 'not compressed'))
        # Bound memory by rendering one complete section at a time.
        for section in dict.fromkeys(e['section'] for e in events):
            notes = [e for e in events if e['section'] == section]
            origin = frame(min(e['start'] for e in notes))
            size = frame(max(e['slot_end'] for e in notes)) - origin
            mix = [array('f', [0]) * size for _ in range(2)]
            for e in notes:
                ch = e['channel']
                offset = frame(e['start']) - origin
                length = frame(e['end']) - frame(e['start'])
                freq = 440 * 2 ** ((e['pitch'] - 69) / 12)
                gain = e['velocity'] / 127 * 0.34
                cycles = freq * length / RATE
                phase = 0.0
                attack_frames = RATE * (.009 if ch == 0 else .027)
                release_frames = RATE * .035
                envelope_scale = min(1.0, (length - 1) / (attack_frames + release_frames))
                attack_frames *= envelope_scale
                release_frames *= envelope_scale
                if cycles < 1:
                    # With less than a cycle, make the onset audible without
                    # claiming its frequency can be heard from this fragment.
                    phase = math.pi / 2
                    limits.append(dict(section=section, voice=('upper', 'lower')[ch],
                                       pitch=e['pitch'], start_tick=e['start'],
                                       duration_ms=1000*length/RATE, cycles=cycles))
                # Drop harmonics above Nyquist. All MIDI fundamentals fit
                # below Nyquist at this sample rate.
                partials = ((1, .82), (2, .15), (3, .07)) if ch == 0 else ((1, .77), (3, .20), (5, .06))
                oscillators = [(2*math.pi*freq*n/RATE, level) for n, level in partials if freq*n < RATE/2]
                for t in range(length):
                    attack = min(1, t / attack_frames)
                    release = min(1, (length-1-t) / release_frames)
                    envelope = attack * release * (.46 + .54 * math.exp(-t/(RATE * (.17 if ch==0 else .7))))
                    sample = sum(level*math.sin(t*omega + phase) for omega, level in oscillators)
                    mix[ch][offset + t] += gain * envelope * sample
            pcm = array('h')
            for glass, reed in zip(*mix):
                pcm.extend((round((.93*glass + .47*reed)*32767), round((.48*glass + .94*reed)*32767)))
            if sys.byteorder != 'little':
                pcm.byteswap()
            output.writeframes(pcm.tobytes())
    return limits
