"""V0: can a stock writer keep each exposure and exact rational timing?"""
from io import BytesIO
import struct
from PIL import Image

for sequence in (['red', 'red', '#00000000'], ['red', '#00000000', 'red']):
    frames = [Image.new('RGBA', (4, 4), c) for c in sequence]
    output = BytesIO()
    frames[0].save(output, 'PNG', save_all=True, append_images=frames[1:],
                   duration=1000 / 12, loop=0, blend=0)
    data = output.getvalue()
    offset = 8
    delays = []
    while offset < len(data):
        length, tag = struct.unpack_from('>I4s', data, offset)
        if tag == b'fcTL':
            delays.append(struct.unpack_from('>HH', data, offset + 8 + 20))
        offset += length + 12
    print('input', sequence, 'encoded frame delays', delays)
