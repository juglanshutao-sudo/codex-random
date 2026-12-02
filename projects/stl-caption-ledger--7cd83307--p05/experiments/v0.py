"""Can an accent straddle extension blocks with private data between them?"""
from pathlib import Path
import hashlib
import json
import unicodedata

data = (Path(__file__).resolve().parents[1] / 'examples/night-quay.stl').read_bytes()
parts = []
for start in range(1024, len(data), 128):
    block = data[start:start + 128]
    if block[1:3] == bytes.fromhex('0102') and block[3] in (0, 255):
        parts.extend((x, start + 16 + i) for i, x in enumerate(block[16:])
                     if x != 0x8f)
index = next(i for i, (v, _) in enumerate(parts) if v == 0xc2)
mark, base = parts[index:index + 2]
result = unicodedata.normalize('NFC', chr(base[0]) + '\u0301')
assert (result, mark[1], base[1]) == ('é', 1151, 1296)
record = {'case': 'cross-block accent', 'result': result, 'source_offsets': [mark[1], base[1]],
          'ignored_private_range': [1152, 1280], 'input_sha256': hashlib.sha256(data).hexdigest()}
print(json.dumps(record, ensure_ascii=False, indent=2))
