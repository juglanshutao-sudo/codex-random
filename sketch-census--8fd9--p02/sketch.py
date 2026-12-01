"""Fixed-size, finite-word HyperLogLog sketch. Python 3.10+, no dependencies."""
import hashlib
import math

P = 6
M = 1 << P
ALPHA = 0.709
MAX_U64 = (1 << 64) - 1


def digest_word(seed, key):
    """Hash a uint64 in a seed-specific namespace using BLAKE2b-64."""
    if not 0 <= seed <= MAX_U64 or not 0 <= key <= MAX_U64:
        raise ValueError("seed and key must be uint64 values")
    digest = hashlib.blake2b(key.to_bytes(8, "big"),
                             key=seed.to_bytes(8, "big"), digest_size=8).digest()
    return int.from_bytes(digest, "big")


class Sketch:
    def __init__(self, width, seed=0):
        if not P < width <= 64:
            raise ValueError("hash width must be 7..64")
        if not 0 <= seed <= MAX_U64:
            raise ValueError("seed must fit uint64")
        self.width = width
        self.seed = seed
        self.suffix_bits = width - P
        self.mask = (1 << self.suffix_bits) - 1
        self.registers = bytearray(M)

    def add_word(self, word):
        """Ingest an already truncated unsigned hash word of self.width bits."""
        if not 0 <= word < 1 << self.width:
            raise ValueError("word does not fit hash width")
        index = word >> self.suffix_bits
        rank = self.suffix_bits + 1 - (word & self.mask).bit_length()
        if rank > self.registers[index]:
            self.registers[index] = rank

    def add_digest(self, digest):
        """Caller supplies a 64-bit digest in the sketch's seed namespace."""
        self.add_word(digest >> (64 - self.width))

    def add(self, key):
        self.add_digest(digest_word(self.seed, key))

    def merge(self, other):
        if (self.width, self.seed) != (other.width, other.seed):
            raise ValueError("merge requires identical width and hash seed")
        self.registers[:] = map(max, self.registers, other.registers)

    def raw(self):
        return ALPHA * M * M / sum(2.0 ** -r for r in self.registers)

    def small(self):
        raw = self.raw()
        zeros = self.registers.count(0)
        if raw <= 2.5 * M and zeros:
            return M * math.log(M / zeros), "linear"
        return raw, "raw"
