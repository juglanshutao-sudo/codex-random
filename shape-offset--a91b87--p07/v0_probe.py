"""Earliest runnable core probe: point/null/point offsets."""
from pathlib import Path
import struct
import tempfile
from records import entries, read_header

header = bytearray(100)
struct.pack_into('>i', header, 0, 9994)
struct.pack_into('<ii', header, 28, 1000, 1)
bodies = [struct.pack('<idd', 1, 0.0, 2.5), struct.pack('<i', 0), struct.pack('<idd', 1, 1.0, 3.5)]
data = b''.join(struct.pack('>ii', i, len(body) // 2) + body for i, body in enumerate(bodies, 1))
struct.pack_into('>i', header, 24, (100 + len(data)) // 2)
with tempfile.TemporaryDirectory() as directory:
    main = Path(directory) / 'points.shp'
    main.write_bytes(header + data)
    with main.open('rb') as source:
        _, size, kind = read_header(source)
        result = list(entries(source, size, kind))
    assert result == [(50, 10), (64, 2), (70, 10)]
    print('verified offsets and lengths in words:', result)
