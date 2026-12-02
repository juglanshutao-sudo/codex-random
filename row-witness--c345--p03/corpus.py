"""Procedural paired grayscale fixtures. No external data."""
import random

STRATA = ("flat", "ramp", "repeated", "shuffled", "switched", "checker", "noise", "narrow")
SEEDS = (7, 23, 103)


def make_image(kind, seed):
    if kind not in STRATA:
        raise ValueError(kind)
    rng = random.Random(seed)
    width = 3 if kind == "narrow" else 64
    height = 24
    seed_row = rng.randbytes(width)
    offset = seed_row[0]
    rows = []
    for y in range(height):
        if kind == "flat":
            row = bytes([offset]) * width
        elif kind == "ramp":
            row = bytes((offset + x * 3 + y * 7) & 255 for x in range(width))
        elif kind == "repeated":
            row = seed_row
        elif kind == "shuffled":
            row = bytearray(seed_row)
            rng.shuffle(row)
        elif kind in ("switched", "narrow"):
            if y // 6 % 2 == 0:
                row = bytes([rng.randrange(256)]) * width
            else:
                row = seed_row
        elif kind == "checker":
            row = bytes((offset + 127 * ((x//3+y//3) % 2)) & 255 for x in range(width))
        else:
            row = rng.randbytes(width)
        rows.append(bytes(row))
    return rows
