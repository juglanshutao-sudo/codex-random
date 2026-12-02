"""Build a tiny authored rev 1 probe with variable trace lengths and signed coordinates."""
import argparse
import struct
from pathlib import Path


def sample_file(lengths=(3, 1, 4), fmt=3, fixed=0, ext=1, blocks=None):
    text = b"C 1 TRACEBOOK VARIABLE-LENGTH GEOMETRY EXAMPLE".ljust(3200)
    binary = bytearray(400)
    for offset, value in ((16, 1000), (20, 3), (24, fmt), (54, 1), (300, 256),
                          (302, fixed), (304, ext)):
        struct.pack_into(">h", binary, offset, value)
    if blocks is None:
        blocks = [b"((SEG: EndText))".ljust(3200)] if ext else []
    out = bytearray(text + binary + b"".join(blocks))
    for n, ns in enumerate(lengths):
        h = bytearray(240)
        struct.pack_into(">i", h, 0, 101 + n)
        struct.pack_into(">i", h, 8, 71)
        struct.pack_into(">i", h, 20, 900 + n)
        struct.pack_into(">h4iH", h, 70, (-100, 10, 0)[n % 3], -12345 - n, 67890,
                         -12200, 67800, 1)
        struct.pack_into(">HH", h, 114, ns, 1000)
        struct.pack_into(">4i", h, 180, -12250, 67850, 900, 1 + n)
        out += h
        width = {1: 4, 2: 4, 3: 2, 4: 4, 5: 4, 8: 1}[fmt]
        for i in range(ns):
            out += (n * 10 + i).to_bytes(width, "big", signed=True)
    return bytes(out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    with args.destination.open("xb") as f:
        f.write(sample_file())
