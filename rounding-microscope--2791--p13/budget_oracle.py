"""Independent checks of propagated errors; all intermediate values are rational."""
import csv
import itertools
import json
import math
import struct
import sys
from collections import Counter
from fractions import Fraction as Q
from operator import add, sub, mul, truediv

from verify import Book
import microscope


OPERATORS = {"add": add, "sub": sub, "mul": mul, "div": truediv}
MODES = ("even", "zero", "up", "down")


def propagation(op, x, y, dx, dy):
    # Algebraic perturbation of the operation with *both* operands changed.
    if op == "add":
        return dx + dy
    if op == "sub":
        return dx - dy
    if op == "mul":
        return x * dy + y * dx + dx * dy
    return (y * dx - x * dy) / (y * (y + dy))


def check_budgets(fmt):
    book = Book(fmt.e, fmt.m)
    inputs = tuple(map(Q, ("-2.1", "-1.375", "-1/3", "-1/131072", "0", "0.125",
                           "1/7", "0.6", "1", "1.125", "1.3", "1.375", "2", "3",
                           "61440", "100000")))
    counts = Counter()
    for x, y, mode, op in itertools.product(inputs, inputs, MODES, OPERATORS):
        row = microscope.trace_operation(fmt, op, str(x), str(y), mode)["budget"]
        xword, yword = book.round(x, False, mode), book.round(y, False, mode)
        finite_stored = max(xword % book.sign, yword % book.sign) < book.infinity
        if op == "div" and y == 0:
            assert row["reason"] == "zero-source-divisor" and row["ideal"] is None
        elif not finite_stored:
            assert row["reason"] == "nonfinite-stored-operand"
        elif op == "div" and yword % book.sign == 0:
            assert row["reason"] == "zero-stored-divisor" and row["on_stored"] is None
        else:
            ideal = OPERATORS[op](x, y)
            dx = Q(book.value(xword)) - x
            dy = Q(book.value(yword)) - y
            drift = propagation(op, x, y, dx, dy)
            middle = ideal + drift
            word = book.round(middle, False, mode)
            assert Q(row["ideal"]) == ideal
            assert Q(row["input_delta"]) == drift
            assert Q(row["on_stored"]) == middle
            if word % book.sign >= book.infinity:
                assert row["reason"] == "nonfinite-result" and row["total"] is None
            else:
                local = Q(book.value(word)) - middle
                assert row["status"] == "complete"
                assert Q(row["rounding_delta"]) == local
                assert Q(row["total"]) == drift + local == Q(book.value(word)) - ideal
        counts[row["reason"] or "complete"] += 1
    print(json.dumps({"format": fmt.name, "budget_checks": counts}, sort_keys=True))


def check_binary16():
    # binary16 and E5M2 share exponent/sign positions up to an 8-bit shift.
    for word in range(65536):
        value = struct.unpack(">e", word.to_bytes(2, "big"))[0]
        high, tail = divmod(word, 256)
        expected = 0x7e if math.isnan(value) else high + int(tail > 128 or (tail == 128 and high % 2))
        source = str(Q.from_float(value)) if value and math.isfinite(value) else str(value)
        actual = microscope.convert(microscope.E5M2, source, "even")["result"]["raw"]
        assert actual == expected, (word, expected, actual)
    print("binary16 to E5M2 ties-to-even: 65536/65536 words")


def print_cases():
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("operation", "left_input", "right_input", "mode", "ideal", "on_stored",
                     "final", "input_delta", "rounding_delta", "total", "reason"))
    for op, x, y in (("sub", "1.125", "1"), ("div", "2", "3"), ("mul", "1.3", "1.3"),
                     ("add", "1.375", "0.125"), ("div", "1", "100000"), ("div", "1", "-inf")):
        for mode in MODES:
            budget = microscope.trace_operation(microscope.E5M2, op, x, y, mode)["budget"]
            writer.writerow((op, x, y, mode,
                             *(budget[k] for k in ("ideal", "on_stored", "final", "input_delta",
                                                   "rounding_delta", "total", "reason"))))


if __name__ == "__main__":
    if sys.argv[1:] == ["--cases"]:
        print_cases()
    else:
        if not __debug__:
            raise RuntimeError("verification requires enabled assertions")
        for fmt in (microscope.TOY4, microscope.E5M2):
            check_budgets(fmt)
        check_binary16()
