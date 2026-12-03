"""Straight-line reference. No scheduler state or arithmetic helper is shared."""
import operator


def sequential(instructions, initial):
    regs = dict(initial)
    results = {}
    operators = {"ADD": operator.add, "SUB": operator.sub, "MUL": operator.mul}
    for idx, (opcode, dest, left, right) in enumerate(instructions, 1):
        number = operators[opcode](regs[left], regs[right])
        unsigned = number % (2 ** 32)
        regs[dest] = unsigned if unsigned < 2 ** 31 else unsigned - 2 ** 32
        results[f"I{idx}"] = regs[dest]
    return regs, results
