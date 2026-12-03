"""Two handcrafted nine-column rows. Column 8 is variable-length bytes."""
import struct

# Row one masks columns 8 and 9. Its null array has three physical bytes.
wire = bytes.fromhex(
    "01 80   01 02 03 04 05 06 07   00000003 aabbcc   007b"
    "00 00   11 12 13 14 15 16 17   00000000          01c8"
)
pos = 0
for row, expected in enumerate([(0, 18, None), (18, 33, 456)], 1):
    start = pos
    flags = wire[pos:pos + 2]
    size = struct.unpack_from(">i", wire, pos + 9)[0]
    pos += 13 + size
    last = struct.unpack_from(">h", wire, pos)[0]
    pos += 2
    result = None if flags[1] & 128 else last
    assert (start, pos, result) == expected
    print(f"row={row} bytes=[{start},{pos}) flags={flags.hex()} array_count={size} column9={result}")
assert pos == len(wire)
