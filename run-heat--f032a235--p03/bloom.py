"""Deterministic, byte-packed Bloom filter over uint32 keys of one immutable run."""
from functools import lru_cache
from hashlib import blake2b
from math import log
from struct import unpack


@lru_cache(maxsize=4096)
def hash_pair(key):
    raw = blake2b(key.to_bytes(4, "big"), digest_size=16).digest()
    first, stride = unpack(">QQ", raw)
    return first, stride | 1


class Bloom:
    def __init__(self, keys, bits_per_key):
        self.bitmap = bytearray((len(keys) * bits_per_key + 7) // 8)
        self.positions_count = max(1, round(bits_per_key * log(2)))
        for key in keys:
            for pos in self.positions(key):
                self.bitmap[pos >> 3] |= 1 << (pos & 7)

    def positions(self, key):
        start, stride = hash_pair(key)
        size = 8 * len(self.bitmap)
        for offset in range(self.positions_count):
            yield (start + offset * stride) % size

    def maybe_contains(self, key):
        return all(self.bitmap[pos >> 3] & (1 << (pos & 7)) for pos in self.positions(key))
