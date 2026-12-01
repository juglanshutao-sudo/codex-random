"""Generate original, deterministic test recordings; no third-party audio."""
import argparse
import math
import struct
from pathlib import Path


def chunk(kind, data):
    return kind + struct.pack('<I', len(data)) + data + bytes(len(data) % 2)


def recording(path, rate, channels, bits, start, samples,
              date='2026-12-01', time='13:30:00', extended=False):
    width = bits // 8
    stride = channels * width
    fmt = struct.pack('<HHIIHH', 65534 if extended else 1, channels, rate,
                      rate * stride, stride, bits)
    if extended:
        fmt += struct.pack('<HHI', 22, bits, 0)
        fmt += bytes.fromhex('0100000000001000800000aa00389b71')
    meta = bytearray(602)
    meta[:16] = b'Splicemark demo.'
    meta[320:338] = (date + time).encode('ascii')
    struct.pack_into('<Q', meta, 338, start)
    pcm = b''.join(s.to_bytes(width, 'little', signed=True) for frame in samples for s in frame)
    body = b'WAVE' + chunk(b'JUNK', b'odd') + chunk(b'fmt ', fmt)
    body += chunk(b'bext', meta) + chunk(b'data', pcm)
    path.write_bytes(b'RIFF' + struct.pack('<I', len(body)) + body)


def generate(out):
    out.mkdir()
    rate = 96000
    ref = 4665600000
    slate = 12000
    for name, shift, length, freqs in [('boom', 0, 48000, [220]),
                                       ('room', 6503, 33000, [330, 440])]:
        def signal(i, f):
            t = i + shift
            if t == slate:
                return 7500000
            return round(900000 * math.sin(2 * math.pi * t * f / rate))
        samples = ([signal(i, f) for f in freqs] for i in range(length))
        recording(out / (name + '.wav'), rate, len(freqs), 24, ref + shift, samples,
                  extended=True)
    print(f'{out}: synthetic 96 kHz PCM24 boom + stereo room; common slate = {ref + slate}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='new directory')
    generate(parser.parse_args().output)
