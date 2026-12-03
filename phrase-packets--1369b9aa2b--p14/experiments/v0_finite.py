"""Test whether a length header and a deterministic last leaf make packets unique."""
import itertools
import json
from collections import Counter

LEAVES = ("AAA", "AAB", "AB", "B")


def packet(source):
    words = []
    rest = source
    while rest:
        matches = [i for i, leaf in enumerate(LEAVES) if rest.startswith(leaf)]
        if matches:
            code = matches[0]
            rest = rest[len(LEAVES[code]):]
        else:
            code = next(i for i, leaf in enumerate(LEAVES) if leaf.startswith(rest))
            rest = ""
        words.append(format(code, "02b"))
    bits = "".join(words)
    padded = bits + "0" * (-len(bits) % 8)
    return len(source).to_bytes(4, "big") + bytes(
        int(padded[i:i+8], 2) for i in range(0, len(padded), 8)
    )


def recover(data):
    n = int.from_bytes(data[:4], "big")
    bits = "".join(format(byte, "08b") for byte in data[4:])
    result = ""
    pos = 0
    while len(result) < n:
        if pos + 2 > len(bits):
            raise ValueError("truncated")
        leaf = LEAVES[int(bits[pos:pos+2], 2)]
        take = n - len(result)
        if leaf[take:].strip("A"):
            raise ValueError("noncanonical suffix")
        result += leaf[:take]
        pos += 2
    if len(bits) - pos > 7 or "1" in bits[pos:]:
        raise ValueError("trailing data")
    return result


def run():
    results = []
    for n in range(9):
        messages = list(map("".join, itertools.product("AB", repeat=n)))
        encoded = set(map(packet, messages))
        assert len(encoded) == len(messages)
        assert all(recover(packet(s)) == s for s in messages)
        accepted = set()
        errors = Counter()
        for byte in range(256):
            data = n.to_bytes(4, "big") + bytes([byte])
            try:
                recover(data)
                accepted.add(data)
            except ValueError as exc:
                errors[str(exc)] += 1
        assert accepted == {data for data in encoded if len(data) == 5}
        results.append(dict(length=n, distinct_encodings=len(encoded),
                            canonical_one_byte_payloads=len(accepted), rejected=dict(errors)))
    print(json.dumps(dict(witnesses={s:packet(s).hex() for s in ("", "A", "AA", "AAA", "AB")},
                          rows=results), indent=2))


if __name__ == "__main__":
    run()
