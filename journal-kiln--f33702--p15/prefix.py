"""Recognize prefixes of canonical UTF-8 operation batches with a fixed byte budget.

Only the uncommon torn-body path uses this grammar. Complete bodies go through
the JSON decoder plus round-trip validation in kiln.py.
"""
from functools import lru_cache
import zlib


@lru_cache(maxsize=1)
def grammar():
    edges = []

    def node():
        edges.append({})
        return len(edges) - 1

    def sequence(start, literal, end):
        """Insert a nonempty literal, sharing trie prefixes with its siblings."""
        here = start
        for byte in literal[:-1]:
            if byte not in edges[here]:
                edges[here][byte] = node()
            here = edges[here][byte]
        edges[here][literal[-1]] = end

    def span(start, low, high, end):
        edges[start].update(dict.fromkeys(range(low, high + 1), end))

    def string(first, inside, after, allow_empty):
        # Ordinary ASCII includes DEL. JSON control codes have canonical spellings.
        span(inside, 0x20, 0x7f, inside)
        edges[inside][ord('"')] = after
        escaped = node()
        edges[inside][ord('\\')] = escaped
        for letter in b'"\\bfnrt':
            edges[escaped][letter] = inside
        for control in range(32):
            if control not in (8, 9, 10, 12, 13):
                sequence(escaped, f"u{control:04x}".encode(), inside)

        # UTF-8 scalar values: exclude overlong forms, surrogates and > U+10FFFF.
        one, two, three = node(), node(), node()
        span(one, 0x80, 0xbf, inside)
        span(two, 0x80, 0xbf, one)
        span(three, 0x80, 0xbf, two)
        span(inside, 0xc2, 0xdf, one)
        span(inside, 0xe1, 0xec, two)
        span(inside, 0xee, 0xef, two)
        span(inside, 0xf1, 0xf3, three)
        for lead, low, high, tail in ((0xe0, 0xa0, 0xbf, one), (0xed, 0x80, 0x9f, one),
                                       (0xf0, 0x90, 0xbf, two), (0xf4, 0x80, 0x8f, two)):
            special = node()
            edges[inside][lead] = special
            span(special, low, high, tail)
        edges[first] = edges[inside].copy()
        if not allow_empty:
            del edges[first][ord('"')]

    start, op, verb, set_key, del_key, sep, value, close, next_op, done = (node() for _ in range(10))
    sequence(start, b'[', op)
    sequence(op, b'["', verb)
    sequence(verb, b'set","', set_key)
    sequence(verb, b'del","', del_key)
    string(set_key, node(), sep, allow_empty=False)
    string(del_key, node(), close, allow_empty=False)
    sequence(sep, b',"', value)
    string(value, node(), close, allow_empty=True)
    sequence(close, b']', next_op)
    sequence(next_op, b']', done)
    sequence(next_op, b',', op)

    # can_finish[n] contains nodes accepting exactly n more bytes. Once two
    # adjacent sets are identical the same recurrence yields that set forever.
    successors = [set(row.values()) for row in edges]
    can_finish = [{done}]
    while True:
        prior = can_finish[-1]
        current = {i for i, targets in enumerate(successors) if targets & prior}
        if current == prior:
            break
        can_finish.append(current)
    return edges, can_finish


@lru_cache(maxsize=4)
def crc_basis(size):
    """A row-echelon basis for the CRC contribution of the final 8*size bits."""
    zero = zlib.crc32(bytes(size))
    pivots = {}
    for bit in range(8 * size):
        candidate = 1 << bit
        residue = zlib.crc32(candidate.to_bytes(size, "big")) ^ zero
        while residue:
            pivot = residue.bit_length() - 1
            if pivot not in pivots:
                pivots[pivot] = (residue, candidate)
                break
            other, mask = pivots[pivot]
            residue ^= other
            candidate ^= mask
    return pivots


def crc_suffix(payload, size, target):
    # CRC is affine over a fixed byte length. Eliminate the contribution of
    # an all-zero suffix, then invert the remaining linear map over GF(2).
    residue = target ^ zlib.crc32(bytes(size), zlib.crc32(payload))
    candidate = 0
    pivots = crc_basis(size)
    while residue:
        row = pivots.get(residue.bit_length() - 1)
        if row is None:
            return None
        delta, mask = row
        residue ^= delta
        candidate ^= mask
    return candidate.to_bytes(size, "big")


def possible(payload, length, body_crc):
    edges, can_finish = grammar()
    state = 0
    for byte in payload:
        state = edges[state].get(byte)
        if state is None:
            return False
    remaining = length - len(payload)
    if state not in can_finish[min(remaining, len(can_finish) - 1)]:
        return False
    if remaining > 4:
        return True
    suffix = crc_suffix(payload, remaining, body_crc)
    if suffix is None:
        return False
    for byte in suffix:
        state = edges[state].get(byte)
        if state is None:
            return False
    return state in can_finish[0]
