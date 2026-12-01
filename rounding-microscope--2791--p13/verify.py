"""Independent codebook oracle. Only the comparisons call the production module."""
import bisect
import decimal
import itertools
import json
import operator
from collections import Counter
from fractions import Fraction as Q

import microscope as impl


class Book:
    def __init__(self, exponent_bits, fraction_bits):
        self.sign = 2 ** (exponent_bits + fraction_bits)
        self.infinity = self.sign - 2 ** fraction_bits
        self.nan = self.infinity + 2 ** (fraction_bits - 1)
        bias = 2 ** (exponent_bits - 1) - 1
        self.grid = [Q(0)]
        # Walk forward one representable gap at a time; append a final ghost
        # binade boundary for the max-finite rounding threshold.
        for previous in range(self.infinity):
            exp_field = previous // 2 ** fraction_bits
            gap = Q(2) ** (max(exp_field, 1) - bias - fraction_bits)
            self.grid.append(self.grid[-1] + gap)

    def value(self, raw):
        magnitude = raw % self.sign
        sign = "-" if raw >= self.sign else ""
        if magnitude > self.infinity:
            return "nan"
        if magnitude == self.infinity:
            return sign + "inf"
        return sign + str(self.grid[magnitude])

    def round(self, x, negative_zero, mode):
        neg = x < 0 or (not x and negative_zero)
        m = abs(x)
        hi = bisect.bisect_left(self.grid, m)
        if hi < self.infinity and self.grid[hi] == m:
            chosen = hi
        elif mode == "zero" or (mode == "up" and neg) or (mode == "down" and not neg):
            chosen = min(hi - 1, self.infinity - 1)
        elif mode != "even" or hi > self.infinity:
            chosen = min(hi, self.infinity)
        else:
            # Enumerate both candidates and compare exact distances, then parity.
            chosen = min((hi-1, hi), key=lambda i: (abs(self.grid[i]-m), i % 2))
        return chosen + self.sign * neg

    def compute(self, a, b, op, mode):
        av, bv = self.value(a), self.value(b)
        operation = {"add": operator.add, "sub": operator.sub,
                     "mul": operator.mul, "div": operator.truediv}[op]
        # Decimal's independently implemented signed zeros, infinities and NaNs
        # supply the special rules. All nonzero finite results use exact Q.
        ctx = decimal.getcontext()
        ctx.rounding = decimal.ROUND_FLOOR if mode == "down" else decimal.ROUND_HALF_EVEN
        def dec(raw):
            return decimal.Decimal(raw) if "/" not in raw else decimal.Decimal(Q(raw).numerator)/decimal.Decimal(Q(raw).denominator)
        ref = operation(dec(av), dec(bv))
        if ref.is_nan():
            return self.nan
        if ref.is_infinite():
            return self.infinity + ref.is_signed()*self.sign
        if not ref:
            return self.sign * ref.is_signed()
        return self.round(operation(Q(av), Q(bv)), False, mode)


def check_format(f):
    book = Book(f.e, f.m)
    counts = Counter()
    for raw in range(2 * book.sign):
        expected = book.value(raw)
        got = impl.describe(f, raw)["value"]
        assert expected == got, (raw, expected, got)
        encoded = impl.convert(f, got, "even")["result"]["raw"]
        assert encoded == (book.nan if got == "nan" else raw)
        counts["all_words_decode_reencode"] += 1
    for left, right in zip(book.grid, book.grid[1:]):
        width = right-left
        for part, sign, mode in itertools.product((Q(1,4), Q(1,2), Q(3,4)), (-1, 1), impl.MODES):
            x = sign*(left + width*part)
            cert = impl.convert(f, str(x), mode)
            assert cert["result"]["raw"] == book.round(x, False, mode), (x, mode, cert)
            assert cert["tie"] == (part == Q(1,2))
            lraw, rraw = [c["raw"] for c in cert["bracket"]]
            li = book.grid.index(left)
            ri = book.grid.index(right)
            if sign < 0:
                li, ri = ri + book.sign, li + book.sign
            assert [lraw, rraw] == [li, ri]
            counts["signed_gap_probes_all_modes"] += 1
    for x, mode in itertools.product([book.grid[-1], -book.grid[-1],
                                      19*book.grid[-1], -19*book.grid[-1]], impl.MODES):
        assert impl.convert(f, str(x), mode)["result"]["raw"] == book.round(x, False, mode)
        counts["extended_range"] += 1
    if f == impl.TOY4:
        for a,b,op,mode in itertools.product(range(2*book.sign), range(2*book.sign),
                                             ("add","sub","mul","div"), impl.MODES):
            got = impl.calculate(f, op, a, b, mode)["result"]["raw"]
            expected = book.compute(a,b,op,mode)
            assert got == expected, (a,b,op,mode,got,expected)
            counts["all_pairs_" + op] += 1
    return counts


if __name__ == "__main__":
    with decimal.localcontext() as ctx:
        for sig in ctx.traps:
            ctx.traps[sig] = False
        for fmt in (impl.TOY4, impl.E5M2):
            print(json.dumps({"format": fmt.name, "checks": check_format(fmt)}, sort_keys=True))
