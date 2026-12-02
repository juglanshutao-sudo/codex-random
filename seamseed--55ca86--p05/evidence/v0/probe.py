"""V0: independent bitwise CRC and file-order frame ledger."""
import collections
from pathlib import Path
import struct

source = Path(__file__).resolve().parents[2] / 'data' / 'ge-wlf.ms3'
data = source.read_bytes()
offset = 0
counts = collections.Counter()
while offset < len(data):
    header = data[offset:offset + 40]
    assert header[:3] == b'MS\x03'
    expected, _, sidlen, extra, payload = struct.unpack_from('<IBBHI', header, 28)
    size = 40 + sidlen + extra + payload
    record = bytearray(data[offset:offset + size])
    assert len(record) == size
    record[28:32] = bytes(4)
    crc = 0xffffffff
    for octet in record:
        crc ^= octet
        for _ in range(8):
            crc = (crc >> 1) ^ (0x82f63b78 if crc & 1 else 0)
    assert crc ^ 0xffffffff == expected
    sid = record[40:40 + sidlen].decode('ascii')
    print(f'{offset:5}  {size}  {sid}  {expected:08x}')
    counts[sid] += 1
    offset += size
print(f'{offset} bytes; {sum(counts.values())} verified frames; {dict(counts)}')
