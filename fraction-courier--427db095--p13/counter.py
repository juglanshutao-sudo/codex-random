"""Two-counter assembly, direct interpreter, and FRACTRAN lowering."""
from dataclasses import dataclass
from itertools import count
from math import isqrt
import re

LABEL = re.compile(r"[a-zA-Z_][a-zA-Z0-9_]*")


@dataclass(frozen=True)
class Instruction:
    line: int
    op: str
    reg: str | None
    targets: tuple[str, ...]


def parse(text):
    code = {}
    for line_no, raw in enumerate(text.splitlines(), 1):
        line = raw.partition("#")[0].strip()
        if not line:
            continue
        name, sep, tail = line.partition(":")
        name = name.strip()
        words = tail.split()
        if not sep or not LABEL.fullmatch(name) or name in code:
            raise ValueError(f"source line {line_no}: invalid or duplicate label {name!r}")
        if not words or len(words) != {"INC": 3, "DEC": 4, "HALT": 1}.get(words[0]):
            raise ValueError(f"source line {line_no}: expected INC reg dst, DEC reg nonzero zero, or HALT")
        reg = words[1] if len(words) > 1 else None
        if reg and reg not in ("A", "B"):
            raise ValueError(f"source line {line_no}: expected register A or B")
        code[name] = Instruction(line_no, words[0], reg, tuple(words[2:]))
    if not code:
        raise ValueError("empty source program")
    for ins in code.values():
        for dst in ins.targets:
            if dst not in code:
                raise ValueError(f"source line {ins.line}: unknown label {dst!r}")
    return code


def step(code, state):
    name, a, b = state
    ins = code[name]
    if ins.op == "HALT":
        return None
    value = a if ins.reg == "A" else b
    if ins.op == "INC":
        target, updated = ins.targets[0], value + 1
    elif value:
        target, updated = ins.targets[0], value - 1
    else:
        target, updated = ins.targets[1], 0
    return (target, updated, b) if ins.reg == "A" else (target, a, updated)


def primes():
    for n in count(5, 2):
        if all(n % d for d in range(3, isqrt(n) + 1, 2)):
            yield n


def symbols(code):
    supply = primes()
    labels = {name: next(supply) for name in code}
    destinations = dict.fromkeys(dst for ins in code.values() for dst in ins.targets)
    temps = {name: next(supply) for name in destinations}
    return {"registers": {"A": 2, "B": 3}, "labels": labels, "jump_to": temps}


def compile_text(code, sym):
    rows = []
    pc, jump = sym["labels"], sym["jump_to"]
    for name, ins in code.items():
        if ins.op == "HALT":
            continue
        base = sym["registers"][ins.reg]
        dest = jump[ins.targets[0]]
        if ins.op == "INC":
            rules = [(base * dest, pc[name], "increment")]
        else:
            rules = [(dest, pc[name] * base, "positive"), (jump[ins.targets[1]], pc[name], "zero")]
        for p, q, comment in rules:
            rows.append(f"{p}/{q}  # L{ins.line} {name} {comment}")
    for name, temp in jump.items():
        rows.append(f"{pc[name]}/{temp}  # arrive at {name}")
    return "\n".join(rows) + ("\n" if rows else "")


def initial(sym, state, bits):
    label, a, b = state
    if min(a, b) < 0:
        raise ValueError("initial counters must be nonnegative")
    if a + b >= bits:
        raise ValueError("initial state exceeds bit budget")
    n = sym["labels"][label] * (1 << a) * 3**b
    if n.bit_length() > bits:
        raise ValueError("initial state exceeds bit budget")
    return n


def decoder(sym):
    labels = {v: k for k, v in sym["labels"].items()}
    temps = {v: k for k, v in sym["jump_to"].items()}

    def decode(n):
        a = (n & -n).bit_length() - 1
        n >>= a
        b = 0
        while n % 3 == 0:
            n //= 3
            b += 1
        if n in labels:
            return "source", (labels[n], a, b)
        if n in temps:
            return "jump", (temps[n], a, b)
        return "invalid", (str(n), a, b)
    return decode
