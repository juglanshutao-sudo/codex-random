"""Build a deterministic, original two-recorder sound-roll for demonstration and tests."""
import argparse
import math
import struct
from pathlib import Path

def chunk(kind, payload):
    return struct.pack("<4sI", kind, len(payload)) + payload + bytes(len(payload) % 2)

def riff(*chunks):
    body = b"WAVE" + b"".join(chunks)
    return b"RIFF" + struct.pack("<I", len(body)) + body

def fmt(channels=2, rate=48000):
    return chunk(b"fmt ", struct.pack("<HHIIHH", 1, channels, rate, rate * channels * 2, channels * 2, 16))

def bext():
    fields = [b'INT stairwell', b'Unit A', b'UA-2026-1130-0001', b'2026-11-30', b'09:00:00']
    sizes = [256, 32, 32, 10, 8]
    value = b''.join(field.ljust(size, b'\0') for field, size in zip(fields, sizes))
    return chunk(b'bext', value + struct.pack('<QH', 1555200000, 1) + bytes(254))

xml = b'''<BWFXML>
<PROJECT>Night Crossing</PROJECT><TAPE>A01</TAPE><SCENE>12B</SCENE><TAKE>03</TAKE>
<CIRCLED>TRUE</CIRCLED><NOTE>Door, "metal" on tail</NOTE>
<TRACK_LIST><TRACK_COUNT>2</TRACK_COUNT>
<TRACK><CHANNEL_INDEX>6</CHANNEL_INDEX><INTERLEAVE_INDEX>2</INTERLEAVE_INDEX><NAME>Lav B</NAME></TRACK>
<TRACK><CHANNEL_INDEX>4</CHANNEL_INDEX><INTERLEAVE_INDEX>1</INTERLEAVE_INDEX><NAME>Boom</NAME></TRACK>
</TRACK_LIST></BWFXML>'''

def make(root):
    for unit in ('Unit A', 'Unit B', 'Wild', 'Damaged'):
        (root / unit).mkdir(parents=True, exist_ok=True)
    tones = b''.join(struct.pack('<hh', int(1600*math.sin(i*2*math.pi*220/48000)),
                                 int(1200*math.sin(i*2*math.pi*330/48000))) for i in range(6000))
    sound = chunk(b'data', tones)
    a = riff(chunk(b'JUNK', b'abc'), fmt(), bext(), sound, chunk(b'iXML', xml))
    (root/'Unit A'/'12B-03.wav').write_bytes(a)
    (root/'Unit B'/'12B-03.wav').write_bytes(riff(fmt(), chunk(b'iXML', xml.replace(b'A01', b'B02')), sound))
    (root/'Wild'/'room.wav').write_bytes(riff(fmt(1), chunk(b'data', tones[0:12000])))
    (root/'Damaged'/'cut.wav').write_bytes(a[:-64])

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('new_directory', type=Path)
    root = parser.parse_args().new_directory
    root.mkdir(parents=True, exist_ok=False)
    make(root)
