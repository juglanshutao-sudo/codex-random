"""Stand-alone length oracle using literal bit strings on a tiny exhaustive domain."""
from itertools import product


def unary_code(value, k):
    divisor = 2 ** k
    quotient, remainder = divmod(value, divisor)
    suffix = format(remainder, f"0{k}b") if k else ""
    return "0" * quotient + "1" + suffix


def parse(bits, k):
    values = []
    while bits:
        end = bits.index("1")
        suffix = bits[end + 1:end + 1 + k]
        if len(suffix) != k:
            raise ValueError("incomplete suffix")
        values.append(end * 2 ** k + (int(suffix, 2) if k else 0))
        bits = bits[end + 1 + k:]
    return values


if __name__ == "__main__":
    cases = 0
    for block in product(range(6), repeat=3):
        for k in range(4):
            bits = "".join(unary_code(value, k) for value in block)
            assert list(block) == parse(bits, k)
            assert len(bits) == sum(1 + k + (value >> k) for value in block)
            cases += 1
    print("literal codeword, decoding and length match:", cases, "small block/parameter combinations")
    assert unary_code(38, 3) == "00001110"
    print("RFC 9639 example: d=38, k=3 =>", unary_code(38, 3))
    for n in [1, 2, 3, 4, 32]:
        rice_bytes = 2 + 1 + (n + 7) // 8
        print(f"zero deltas={n}, bytes beyond common header: Rice={rice_bytes}, ULEB={n}")
