"""Binary VT deletion decoder and lexicographic enumerative codec."""
import argparse
import json
from math import gcd, isqrt
from pathlib import Path


def require_class(n, a):
    if type(n) is not int or type(a) is not int or not (n >= 1 and 0 <= a <= n):
        raise ValueError("need n >= 1 and a syndrome from 0 through n")


def require_bits(word, n):
    if not isinstance(word, str) or len(word) != n or set(word) - {"0", "1"}:
        raise ValueError(f"expected exactly {n} binary digits")


def moment(word):
    return sum(i for i, b in enumerate(word, 1) if b == "1")


def decode(n, a, received):
    require_class(n, a)
    require_bits(received, n - 1)
    weighted = moment(received)
    delta = (a - weighted) % (n + 1)
    weight = received.count("1")
    if delta <= weight:
        bit, opposite, earlier = "0", "1", weight - delta
    else:
        bit, opposite, earlier = "1", "0", delta - 1 - weight
    first = 0
    while earlier:
        if received[first] == opposite:
            earlier -= 1
        first += 1
    last = first
    while last < len(received) and received[last] == bit:
        last += 1
    return dict(format="lost-bit/1", n=n, a=a, received=received,
                codeword=received[:first] + bit + received[first:],
                deleted_bit=bit, first_position=first+1, last_position=last+1,
                received_moment=weighted, deficiency=delta, weight=weight)


def verify(c, *, expected_input=None):
    """Check certificate by recomputing membership, deletion and maximal run."""
    if not isinstance(c, dict) or c.get("format") != "lost-bit/1":
        raise ValueError("unknown certificate format")
    n, a, word, shorter = (c[k] for k in ("n", "a", "codeword", "received"))
    require_class(n, a)
    require_bits(word, n)
    require_bits(shorter, n - 1)
    if expected_input is not None:
        expected_n, expected_a, expected_word = expected_input
        require_class(expected_n, expected_a)
        require_bits(expected_word, expected_n - 1)
        if (n, a, shorter) != (expected_n, expected_a, expected_word):
            raise ValueError("receipt differs from the supplied channel input")
    lo, hi = c["first_position"], c["last_position"]
    if type(lo) is not int or type(hi) is not int or not (1 <= lo <= hi <= n):
        raise ValueError("invalid claimed deletion interval")
    bit = c["deleted_bit"]
    if bit not in ("0", "1") or word[lo-1:hi] != bit * (hi-lo+1):
        raise ValueError("interval must be a constant run of the deleted bit")
    if (lo > 1 and word[lo-2] == bit) or (hi < n and word[hi] == bit):
        raise ValueError("interval omits equivalent deletion positions")
    if word[:lo-1] + word[lo:] != shorter or moment(word) % (n+1) != a:
        raise ValueError("deletion or codeword syndrome mismatch")
    m = moment(shorter)
    expected = dict(weight=shorter.count("1"), received_moment=m,
                    deficiency=(a-m) % (n+1))
    if any(type(c[k]) is not int or c[k] != value for k, value in expected.items()):
        raise ValueError("incorrect arithmetic witness")
    return True


def divisors(number):
    for d in range(1, isqrt(number) + 1):
        if number % d == 0:
            yield d
            if d != number // d:
                yield number // d


def mobius(number):
    sign = 1
    p = 2
    while p*p <= number:
        if number % p == 0:
            number //= p
            if number % p == 0:
                return 0
            sign = -sign
        p += 1
    return -sign if number > 1 else sign


def class_size(n, a):
    """Evaluate the VT count using odd divisors and integer Ramanujan sums."""
    require_class(n, a)
    if n > 10000:
        raise ValueError("exact decimal size output supports n <= 10000")
    mod = n + 1
    total = 0
    for d in divisors(mod):
        if d % 2:
            coefficient = sum(k * mobius(d // k) for k in divisors(gcd(d, a)))
            total += coefficient << (mod // d)
    return total // (2*mod)


class Codebook:
    """Count suffixes of each residual syndrome without visiting all 2**n words."""
    def __init__(self, n, a):
        require_class(n, a)
        if n > 256:
            raise ValueError("lexicographic codec supports n <= 256")
        self.n, self.a = n, a
        mod = n+1
        self.rows = [[0] * mod for _ in range(n+2)]
        self.rows[n+1][0] = 1
        for pos in range(n, 0, -1):
            child = self.rows[pos+1]
            self.rows[pos] = [child[r] + child[(r-pos) % mod] for r in range(mod)]

    @property
    def size(self):
        return self.rows[1][self.a]

    def unrank(self, index):
        if type(index) is not int or not 0 <= index < self.size:
            raise ValueError(f"index must be in [0, {self.size})")
        residual, out = self.a, []
        for pos in range(1, self.n+1):
            zeros = self.rows[pos+1][residual]
            if index < zeros:
                out.append("0")
            else:
                out.append("1")
                index -= zeros
                residual = (residual-pos) % (self.n+1)
        return "".join(out)

    def rank(self, word):
        require_bits(word, self.n)
        residual, index = self.a, 0
        for pos, bit in enumerate(word, 1):
            if bit == "1":
                index += self.rows[pos+1][residual]
                residual = (residual-pos) % (self.n+1)
        if residual:
            raise ValueError("word is outside requested syndrome class")
        return index


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    for cmd, operands in (("size", ()), ("encode", ("index",)), ("rank", ("word",)),
                          ("decode", ("received",)), ("verify", ("certificate",))):
        action = sub.add_parser(cmd)
        if cmd != "verify":
            action.add_argument("n", type=int)
            action.add_argument("a", type=int)
        else:
            action.add_argument("--expect", nargs=3, metavar=("N", "A", "RECEIVED"),
                                help="compare receipt against separately known input")
        for operand in operands:
            action.add_argument(operand, type=int if operand == "index" else str)
    args = parser.parse_args()
    try:
        if args.cmd == "verify":
            channel_input = None
            if args.expect is not None:
                n, a, received = args.expect
                channel_input = int(n), int(a), received
            verify(json.loads(Path(args.certificate).read_text(encoding="utf-8")),
                   expected_input=channel_input)
            result = {"valid": True}
        elif args.cmd == "decode":
            result = decode(args.n, args.a, args.received)
        elif args.cmd == "size":
            result = {"size": class_size(args.n, args.a)}
        else:
            book = Codebook(args.n, args.a)
            if args.cmd == "rank":
                result = {"index": book.rank(args.word)}
            else:
                result = {"word": book.unrank(args.index)}
        print(json.dumps(result, indent=2))
    except (KeyError, ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
