"""Bit-packed filters and random-oracle false-positive models for Bloom Orchard."""

from dataclasses import dataclass
from decimal import Decimal, localcontext
from functools import lru_cache
from hashlib import blake2b
from math import comb, expm1
import struct


@dataclass(frozen=True)
class Layout:
    bits: int
    block: int
    probes: int
    routing: str = "uniform"

    def __post_init__(self):
        if self.bits < 8 or self.bits % 8:
            raise ValueError("bits must be positive and divisible by 8")
        if self.block < 8 or self.block % 8 or self.bits % self.block:
            raise ValueError("block must be a byte multiple and divide bits")
        if not 1 <= self.probes <= 6:
            raise ValueError("probes must be between 1 and 6")
        if self.routing not in ("uniform", "skew"):
            raise ValueError("routing must be uniform or skew")
        if self.routing == "skew" and self.blocks % 4:
            raise ValueError("skew needs a multiple of four blocks")

    @property
    def blocks(self):
        return self.bits // self.block

    def groups(self):
        """(Number of blocks, total routing mass) in contiguous strata."""
        if self.routing == "uniform":
            return [(self.blocks, 1.0)]
        return [(self.blocks // 4, 0.75), (3 * self.blocks // 4, 0.25)]


def hash_words(key, seed):
    if not 0 <= seed < 2**64:
        raise ValueError("seed must be an unsigned 64-bit integer")
    digest = blake2b(key, key=seed.to_bytes(8, "big"), person=b"BloomOrchard-v1").digest()
    return struct.unpack(">8Q", digest)


def block_index(layout, words):
    if layout.routing == "uniform":
        return (words[1] * layout.blocks) >> 64
    quarter = layout.blocks // 4
    if words[0] >> 62 < 3:
        return (words[1] * quarter) >> 64
    return quarter + ((words[1] * (3 * quarter)) >> 64)


def positions(layout, words):
    base = block_index(layout, words) * layout.block
    return tuple(base + ((word * layout.block) >> 64)
                 for word in words[2:2 + layout.probes])


class Filter:
    def __init__(self, layout):
        self.layout = layout
        self.bitmap = bytearray(layout.bits // 8)

    def add(self, positions_):
        for bit in positions_:
            self.bitmap[bit // 8] |= 1 << (bit % 8)

    def contains(self, positions_):
        return all(self.bitmap[bit // 8] & (1 << (bit % 8)) for bit in positions_)

    def occupancy(self):
        stride = self.layout.block // 8
        return [sum(byte.bit_count() for byte in self.bitmap[i:i + stride])
                for i in range(0, len(self.bitmap), stride)]


def conditional_fpr(layout, occupied):
    """Probability on a built filter, given fresh independent query words."""
    result = 0.0
    start = 0
    for count, mass in layout.groups():
        group = occupied[start:start + count]
        result += mass * sum((ones / layout.block) ** layout.probes for ones in group) / count
        start += count
    return result


@lru_cache(maxsize=512)
def block_fpr(width, probes, inserts, mass_numerator, mass_denominator):
    """Expected acceptance given a query to this block, with ideal independent draws."""
    if inserts == 0:
        return 0.0
    # Inclusion-exclusion cancels near zero. Use extra precision before rounding.
    with localcontext() as ctx:
        ctx.prec = 70
        b = Decimal(width)
        mass = Decimal(mass_numerator) / Decimal(mass_denominator)
        distinct = [Decimal(1)]
        for _ in range(probes):
            following = [Decimal(0)] * (len(distinct) + 1)
            for d, probability in enumerate(distinct):
                following[d] += probability * d / b
                following[d + 1] += probability * (1 - Decimal(d) / b)
            distinct = following
        avoiding = [(1 - mass + mass * (1 - Decimal(i) / b) ** probes) ** inserts
                    for i in range(min(probes, width) + 1)]
        prediction = Decimal(0)
        for d in range(min(probes, width) + 1):
            covered = sum((-1) ** i * comb(d, i) * avoiding[i] for i in range(d + 1))
            prediction += distinct[d] * covered
        return float(prediction)


def finite_fpr(layout, inserts):
    result = 0.0
    for count, mass in layout.groups():
        numerator, denominator = mass.as_integer_ratio()
        result += mass * block_fpr(layout.block, layout.probes, inserts,
                                   numerator, denominator * count)
    return result


def naive_fpr(layout, inserts):
    return (-expm1(-layout.probes * inserts / layout.bits)) ** layout.probes
