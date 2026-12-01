"""CRC32 of repeated four-byte words without materializing the logical span."""
import functools
import zlib


def apply(operator, value):
    """Apply a 32-column binary matrix to the bits of a reflected CRC."""
    result = 0
    while value:
        bit = value & -value
        result ^= operator[bit.bit_length() - 1]
        value ^= bit
    return result


def square(operator):
    return tuple(apply(operator, column) for column in operator)


@functools.lru_cache(maxsize=64)
def word_shift(power):
    """Operator for shifting a finalized CRC over 4 * 2**power bytes."""
    if power:
        return square(word_shift(power - 1))
    # One zero bit in the reflected IEEE polynomial representation.
    operator = (0xEDB88320,) + tuple(1 << bit for bit in range(31))
    for _ in range(5):
        operator = square(operator)
    return operator


def append_words(prefix_crc, word, count):
    """Append count copies of word to the data represented by prefix_crc."""
    if len(word) != 4 or count < 0:
        raise ValueError("expected a four-byte word and nonnegative count")
    if count <= 16384:
        return zlib.crc32(word * count, prefix_crc)
    # For two concatenated streams, shift the left CRC then XOR the right CRC.
    run_crc = zlib.crc32(word)
    power = 0
    while count:
        shift = word_shift(power)
        if count & 1:
            prefix_crc = apply(shift, prefix_crc) ^ run_crc
        count >>= 1
        if count:
            run_crc = apply(shift, run_crc) ^ run_crc
        power += 1
    return prefix_crc
