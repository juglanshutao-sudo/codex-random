"""Extract the four physical MSBs of Pillow's one-red-pixel regression file."""
import json
from pathlib import Path
from PIL import Image

path = Path(__file__).resolve().parents[1] / 'samples/p_4_planes.pcx'
data = path.read_bytes()
assert data[2:4] == bytes((1, 1)) and data[65:68] == bytes((4, 2, 0))
offsets = [128, 130, 132, 134]
bits = [data[offset] >> 7 for offset in offsets]
index = sum(bit << plane for plane, bit in enumerate(bits))
rgb = tuple(data[16 + index * 3:19 + index * 3])
with Image.open(path) as image:
    assert index == image.getpixel((0, 0)) and rgb == image.convert('RGB').getpixel((0, 0))
print(json.dumps(dict(offsets=offsets, bits=bits, index=index, palette_offset=16 + 3 * index, rgb=rgb)))
