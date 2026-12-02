"""Binary-direction crossings; bit i in a row represents the pixel in column i."""

from math import pi, sqrt


def crossings(rows):
    """Count all transitions along H, V, rising and falling diagonals.

    Bit shifts include transitions into the infinite zero exterior at either end
    of a scan line. A final all-zero row closes the last occupied scan line.
    Rows are ordered in increasing Cartesian y.
    """
    h = v = rising = falling = previous = 0
    for row in (*rows, 0):
        h += (row ^ (row << 1)).bit_count()
        v += (row ^ previous).bit_count()
        rising += (row ^ (previous << 1)).bit_count()
        falling += ((row << 1) ^ previous).bit_count()
        previous = row
    return h, v, rising, falling


def estimates(counts, pitch):
    h, v, rising, falling = counts
    edge = pitch * (h + v)
    return {
        "edges": edge,
        "crofton2": pi * edge / 4,
        "crofton4": pi * (edge + pitch * (rising + falling) / sqrt(2)) / 8,
    }
