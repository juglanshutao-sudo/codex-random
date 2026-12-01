"""Regenerate the original BGZF examples without an external compressor."""
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).parent

def member(data, extra=b''):
    encoder = zlib.compressobj(wbits=-15)
    payload = encoder.compress(data) + encoder.flush()
    size = 26 + len(extra) + len(payload)
    header = bytes.fromhex('1f8b08040000000000ff') + struct.pack('<H', 6 + len(extra))
    return (header + extra + b'BC' + struct.pack('<HH', 2, size - 1)
            + payload + struct.pack('<II', zlib.crc32(data), len(data)))

if __name__ == '__main__':
    archive = b''.join(member(x) for x in (b'abcd', b'EFG', b'hijkl', b''))
    (ROOT / 'three.bgz').write_bytes(archive)
    (ROOT / 'truncated.bgz').write_bytes(archive[:60])
    (ROOT / 'bad-length.gzi').write_bytes(struct.pack('<QQ', 1, 32))
