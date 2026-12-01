"""Mechanism spike: compare P-at-field with hand-assembled REL8 bytes."""
import struct

base = 0x40
# byte 0 stores the displacement to a label on byte 3; byte 3 points back.
image = bytearray.fromhex("00 90 90 00")
for field, target, addend in [(0, 3, -1), (3, 0, 0)]:
    place = base + field
    symbol = base + target
    delta = symbol + addend - place
    struct.pack_into("b", image, field, delta)
    print(f"P={place:#04x} S={symbol:#04x} A={addend:+d} -> {delta:+d}")
assert image.hex() == "029090fd"
print("image:", image.hex(" "))
for value in [-129, -128, 127, 128]:
    try:
        print(f"{value:+d}:", struct.pack("b", value).hex())
    except struct.error:
        print(f"{value:+d}: overflow")
