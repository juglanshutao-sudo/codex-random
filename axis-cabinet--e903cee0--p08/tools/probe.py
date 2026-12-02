"""V0 probe. Decode the first weight segment map directly and check an interior point."""
import json
import struct
from pathlib import Path

from fontTools.ttLib import TTFont

path = Path(__file__).resolve().parents[1] / 'fixtures/NotoSansArmenian-VF.ttf'
font = TTFont(path)
data = path.read_bytes()
count = struct.unpack_from('>H', data, 4)[0]
offsets = {}
for index in range(count):
    tag, _, offset, size = struct.unpack_from('>4sIII', data, 12 + index * 16)
    offsets[tag] = offset
fvar, avar = offsets[b'fvar'], offsets[b'avar']
axis_offset = fvar + struct.unpack_from('>H', data, fvar + 4)[0]
tag, lo, default, hi = struct.unpack_from('>4siii', data, axis_offset)
design = 250
lo, default, hi = [x / 65536 for x in (lo, default, hi)]
linear = (design - default) / (default - lo)
size = struct.unpack_from('>H', data, avar + 8)[0]
points = [(x / 16384, y / 16384) for x,y in
          struct.iter_unpack('>hh', data[avar+10:avar+10+size*4])]
left, right = next((a, b) for a, b in zip(points, points[1:]) if a[0] <= linear <= b[0])
mapped = left[1] + (linear-left[0]) * (right[1]-left[1]) / (right[0]-left[0])
oracle = font.normalizeLocation({'wght': design})['wght']
assert abs(mapped-oracle) < 1e-12 and abs(linear-oracle) > 0.1
print(json.dumps(dict(tag=tag.decode(), design=design, linear=linear, segment=[left,right],
                      mapped=mapped, fonttools=oracle), indent=2))
