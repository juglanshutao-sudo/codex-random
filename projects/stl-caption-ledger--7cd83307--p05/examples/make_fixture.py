"""Rebuild the invented Night Ferry archive excerpt byte for byte."""
from pathlib import Path
import struct


def block(number, extension, payload, start=(1, 0, 13, 12), end=(1, 0, 17, 0),
          comment=0, group=0):
    assert len(payload) <= 112
    head = struct.pack('<BHB', group, number, extension)
    return (head + bytes((0, *start, *end, 20, 2, comment))
            + payload.ljust(112, b'\x8f'))


def header(blocks, subtitles, table=b'00', rate=b'25'):
    gsi = bytearray(b' ' * 1024)
    gsi[:16] = b'850STL' + rate + b'.011' + table + b'09'
    gsi[16:26] = b'Night quay'
    gsi[238:255] = f'{blocks:05}{subtitles:05}0014023'.encode()
    gsi[255:274] = b'1010000000100131211'
    return bytes(gsi)


def sample():
    prefix = b'\x0b' + b'Harbour bell. The last ferry crosses the estuary.\x8a' + b'A lamp shines over the landing.\x8a'
    prefix += b' ' * (107 - len(prefix)) + b'Caf\xc2'
    assert len(prefix) == 111
    prefix = b' ' + prefix
    return header(4, 2) + b''.join([
        block(513, 0, prefix),
        block(513, 254, b'ARCHIVE COPY 17'),
        block(513, 255, b'e du port.\x0a', (0, 0, 0, 0), (0, 0, 0, 0)),
        block(514, 255, b'Confirm speaker name.', (1, 0, 20, 0), (1, 0, 21, 0), 1),
    ])


if __name__ == '__main__':
    Path(__file__).with_name('night-quay.stl').write_bytes(sample())
