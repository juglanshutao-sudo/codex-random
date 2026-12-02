"""Single-strip, little-endian, 16-bit unsigned label TIFF, zero-based top left."""
from array import array
from struct import pack, unpack
import sys

TAGS = 11
PIXELS = 8 + 2 + 12 * TAGS + 4


def write_header(file, width, height):
    entries = [(256, 4, width), (257, 4, height), (258, 3, 16), (259, 3, 1),
               (262, 3, 1), (273, 4, PIXELS), (277, 3, 1), (278, 4, height),
               (279, 4, width * height * 2), (284, 3, 1), (339, 3, 1)]
    file.write(b'II' + pack('<HIH', 42, 8, len(entries)))
    for tag, field_type, value in entries:
        file.write(pack('<HHII', tag, field_type, 1, value))
    file.write(pack('<I', 0))


def append_runs(file, runs):
    row = array('H')
    for count, label in runs:
        row.extend(array('H', [label]) * count)
    if sys.byteorder != 'little':
        row.byteswap()
    row.tofile(file)


def lookup(file, width, height, x, y):
    if not (0 <= x < width and 0 <= y < height):
        raise ValueError('pixel outside canvas')
    # Only open sheets produced by this program. Check the exact TIFF layout.
    from io import BytesIO
    expected = BytesIO()
    write_header(expected, width, height)
    if file.read(PIXELS) != expected.getvalue():
        raise ValueError('label TIFF header differs from report')
    file.seek(0, 2)
    if file.tell() != PIXELS + 2 * width * height:
        raise ValueError('label TIFF size differs from report')
    file.seek(PIXELS + 2 * (y * width + x))
    return unpack('<H', file.read(2))[0]
