"""V0: sample the pinned fixture directly, using only its published layout."""
from pathlib import Path
import hashlib
import struct
import json

data = (Path(__file__).resolve().parents[1] / 'fixtures/test_group_fields.dat').read_bytes()
assert len(data) == 35280
rows = []
# The second table has an extra 8-byte scalar preceding each set of pairs.
for table, row, outer, inner, member, start in [
    ('two_group_fields', 1, 1, 1, 1, 0),
    ('two_group_fields', 21, 10, 5, 2, 20*800 + 9*80 + 4*16 + 8),
    ('three_group_fields', 1, 1, None, 1, 16800),
    ('three_group_fields', 21, 10, 5, 2, 16800 + 20*880 + 9*88 + 8 + 4*16 + 8),
]:
    raw = data[start:start+8]
    rows.append(dict(table=table, record=row, outer=outer, inner=inner, member=member,
                     start=start, stop=start+8, hex=raw.hex(), decoded=struct.unpack('>d',raw)[0]))
assert rows[0]['decoded'] == 267.01802737462884 and rows[2]['decoded'] == 0.0
assert rows[-1]['stop'] == len(data)
print(json.dumps(dict(bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),cells=rows),indent=2))
