"""Build boundary-only perturbations of the observed records for a supervised drill."""
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from seamseed import record_crc


def frames(data):
    offset = 0
    out = []
    while offset < len(data):
        if data[offset:offset + 3] != b'MS\x03':
            raise ValueError('input is not a miniSEED 3 frame')
        size = 40 + sum(struct.unpack_from('<BHI', data, offset + 33))
        frame = data[offset:offset + size]
        if len(frame) != size:
            raise ValueError('truncated frame')
        out.append(frame)
        offset += size
    return out


def with_rate(frame, new_rate):
    altered = bytearray(frame)
    struct.pack_into('<d', altered, 16, new_rate)
    struct.pack_into('<I', altered, 28, record_crc(altered[:40], altered[40:]))
    return bytes(altered)


def build(dest):
    dest.mkdir(parents=True, exist_ok=True)
    parts = frames((ROOT / 'data/ge-wlf.ms3').read_bytes())
    broken = bytearray(parts[2])
    broken[-10] ^= 1
    scenarios = {
        'removed': parts[:2] + parts[3:],
        'duplicate': parts[:14] + [parts[13]] + parts[14:],
        'shuffled': parts[:3] + [parts[5], parts[3], parts[4]] + parts[6:],
        'bad-crc': parts[:2] + [bytes(broken)] + parts[3:],
        'rate': parts[:6] + [with_rate(parts[6], 10.0)] + parts[7:],
    }
    for name, rows in scenarios.items():
        (dest / (name + '.ms3')).write_bytes(b''.join(rows))


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit('usage: python tools/scenarios.py OUTPUT_DIRECTORY')
    build(Path(sys.argv[1]))
