"""Generate original synthetic Ogg framing fixtures, without using the parser."""
import struct
from pathlib import Path


def page(serial, seq, flags, gp, laces, body):
    assert sum(laces) == len(body)
    raw = bytearray(b'OggS' + struct.pack('<BBqIIIB', 0, flags, gp, serial, seq, 0,
                                          len(laces)) + bytes(laces) + body)
    value = 0
    for byte in raw:
        value ^= byte << 24
        for _ in range(8):
            value = ((value << 1) ^ (0x04c11db7 if value & 0x80000000 else 0)) & 0xffffffff
    struct.pack_into('<I', raw, 22, value)
    return bytes(raw)


def pages():
    return [
        page(17, 0, 2, 0, [1], b'A'),
        page(34, 0, 2, 0, [1], b'B'),
        page(17, 1, 0, -1, [255], bytes(range(255))),
        page(34, 1, 4, 8, [0, 5], b'music'),
        page(17, 2, 1, 42, [0, 255], b'Z' * 255),
        page(17, 3, 5, 85, [255, 0, 3], b'Q' * 255 + b'end'),
        page(51, 0, 2, 0, [1], b'C'),
        page(51, 1, 4, 6, [6], b'chain2'),
    ]


def make():
    rows = pages()
    damaged = bytearray(rows[4])
    damaged[-1] ^= 1
    fake = page(96, 0, 6, 0, [3], b'bad')[:-1] + b'!'
    return {'interleaved.ogg': b''.join(rows),
            'damaged.ogg': b''.join([*rows[:4], damaged, fake, *rows[5:]]),
            'missing-page.ogg': b''.join(rows[:4] + rows[5:])}


if __name__ == '__main__':
    for name, data in make().items():
        Path(__file__).with_name(name).write_bytes(data)
