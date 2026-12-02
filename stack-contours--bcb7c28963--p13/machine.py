"""Straight-line verifier and exact arithmetic VM. No parser or planner calls."""
from fractions import Fraction
from operator import add, sub, mul, truediv
from language import NAME, NAT, MAX_NODES, Problem

OPS = {"ADD": add, "SUB": sub, "MUL": mul, "DIV": truediv}
ALL_BINARY = set(OPS) | {"R" + op for op in OPS}
MAX_BITS = 8192


def inspect_code(code):
    if type(code) is not list or not 1 <= len(code) <= MAX_NODES:
        raise Problem(f"code must contain 1–{MAX_NODES} instructions")
    heights = []
    height = 0
    for pc, ins in enumerate(code):
        if type(ins) is not list or not ins or type(ins[0]) is not str:
            raise Problem(f"pc {pc}: malformed instruction")
        op = ins[0]
        if op in ("PUSH", "LOAD"):
            pattern = NAT if op == "PUSH" else NAME
            if len(ins) != 2 or type(ins[1]) is not str or not pattern.fullmatch(ins[1]):
                raise Problem(f"pc {pc}: invalid operand for {op}")
            height += 1
        elif op in ALL_BINARY or op in ("NEG", "POS"):
            if len(ins) != 1:
                raise Problem(f"pc {pc}: unexpected operand for {op}")
            required = 2 if op in ALL_BINARY else 1
            if height < required:
                raise Problem(f"pc {pc}: {op} requires {required} values at height {height}")
            height += 1 - required
        else:
            raise Problem(f"pc {pc}: unknown opcode {op!r}")
        heights.append(height)
    if height != 1:
        raise Problem(f"final stack height must be 1, found {height}")
    return heights


def check_budget(heights, budget):
    peak = max(heights)
    if budget is not None and budget < 0:
        raise Problem("budget must be nonnegative")
    if budget is not None and budget < peak:
        pc = next(i for i, height in enumerate(heights) if height > budget)
        raise Problem(f"requires {peak} slots, budget {budget}; first excess at pc {pc} (height {heights[pc]})")
    return peak


def execute(code, env, budget=None, trace=None):
    heights = inspect_code(code)
    check_budget(heights, budget)
    names = {ins[1] for ins in code if ins[0] == "LOAD"}
    missing = sorted(names - env.keys())
    if missing:
        raise Problem(f"missing variables: {', '.join(missing)}")
    stack = []
    for pc, ins in enumerate(code):
        op = ins[0]
        if op == "PUSH":
            stack.append(Fraction(int(ins[1])))
        elif op == "LOAD":
            stack.append(env[ins[1]])
        elif op == "NEG":
            stack[-1] = -stack[-1]
        elif op != "POS":
            b, a = stack.pop(), stack.pop()
            if op.startswith("R"):
                a, b, op = b, a, op[1:]
            if op == "DIV" and not b:
                raise Problem(f"pc {pc}: division by zero")
            stack.append(OPS[op](a, b))
        value = stack[-1]
        if max(value.numerator.bit_length(), value.denominator.bit_length()) > MAX_BITS:
            raise Problem(f"pc {pc}: value exceeds {MAX_BITS}-bit rational limit")
        if trace:
            trace(pc, ins, stack)
    return stack[0]
