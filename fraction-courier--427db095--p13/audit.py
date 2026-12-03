"""Compare a loaded fraction table with every legal source and jump phase.

A reduced denominator 2^i * 3^j * r divides c * 2^a * 3^b exactly when
r divides c, i <= a, and j <= b. Thus finite threshold cells cover the
entire nonnegative counter plane at each control prime c.
"""
from fractions import Fraction


def guard(denominator):
    twos = (denominator & -denominator).bit_length() - 1
    residue = denominator >> twos
    threes = 0
    while residue % 3 == 0:
        threes += 1
        residue //= 3
    return twos, threes, residue


def expected_ratio(code, symbols, phase, label, a, b):
    c = symbols["labels"][label]
    if phase == "jump":
        return Fraction(c, symbols["jump_to"][label])
    ins = code[label]
    if ins.op == "HALT":
        return None
    r = symbols["registers"][ins.reg]
    jump = symbols["jump_to"]
    if ins.op == "INC":
        return Fraction(jump[ins.targets[0]] * r, c)
    value = a if ins.reg == "A" else b
    if value > 0:
        return Fraction(jump[ins.targets[0]], c * r)
    return Fraction(jump[ins.targets[1]], c)


def integer_field(value):
    # Decimal JSON encoders may impose a digit limit; hex remains exact.
    return hex(value) if value.bit_length() > 14000 else value


def check(code, symbols, table):
    rules = [(index, Fraction(p, q), *guard(q)) for index, (p, q) in enumerate(table, 1)]
    count = 0
    phases = 0
    for phase, markers in (("source", symbols["labels"]), ("jump", symbols["jump_to"])):
        for label, control in markers.items():
            candidates = [(idx, f, i, j) for idx, f, i, j, residue in rules if control % residue == 0]
            a_cuts = {0, *(i for _, _, i, _ in candidates)}
            b_cuts = {0, *(j for _, _, _, j in candidates)}
            ins = code[label]
            if phase == "source" and ins.op == "DEC":
                (a_cuts if ins.reg == "A" else b_cuts).add(1)
            for a in sorted(a_cuts):
                for b in sorted(b_cuts):
                    count += 1
                    rule, actual = next(((idx, f) for idx, f, i, j in candidates if i <= a and j <= b),
                                        (None, None))
                    expected = expected_ratio(code, symbols, phase, label, a, b)
                    if expected != actual:
                        n = control * (1 << a) * 3**b
                        witness = dict(phase=phase, label=label, line=ins.line, A=a, B=b,
                                       integer=integer_field(n), rule=rule)
                        for name, ratio in (("expected", expected), ("actual", actual)):
                            witness[name] = None if ratio is None else integer_field(n // ratio.denominator * ratio.numerator)
                        yield {"event": "counterexample", **witness}
                        return
            phases += 1
            yield {"event": "partition", "phase": phase, "label": label, "control": control,
                   "A_cuts": sorted(a_cuts), "B_cuts": sorted(b_cuts)}
    yield {"event": "verified", "control_phases": phases, "threshold_cells": count}
