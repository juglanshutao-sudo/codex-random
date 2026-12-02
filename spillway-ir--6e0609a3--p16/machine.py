"""Target ISA. This module knows nothing about SSA or the allocator."""
from collections import Counter

WIDTHS = (8, 16, 32, 64)
LAYOUT = {"ARG": "wri", "IMM": "wrn", "ADD": "wrrr", "SUB": "wrrr",
          "MUL": "wrrr", "AND": "wrrr", "OR": "wrrr", "XOR": "wrrr",
          "LD": "rs", "ST": "sr", "RET": "wr"}


class Trap(ValueError):
    pass


def check(image):
    if type(image) is not dict or set(image) != {"registers", "slots", "code"}:
        raise Trap("invalid image header")
    k, slots, code = (image[key] for key in ("registers", "slots", "code"))
    if type(k) is not int or not 2 <= k <= 32:
        raise Trap("bad hardware register count")
    if type(code) is not list or not code:
        raise Trap("empty target")
    if type(slots) is not int or not 0 <= slots <= len(code):
        raise Trap("bad frame size")
    nxt = 0
    for pc, row in enumerate(code):
        if not isinstance(row, list) or not row or type(row[0]) is not str or row[0] not in LAYOUT:
            raise Trap(f"pc {pc}: unknown instruction")
        op = row[0]
        fmt = LAYOUT[op]
        if len(row) != len(fmt) + 1:
            raise Trap(f"pc {pc}: wrong arity")
        for kind, val in zip(fmt, row[1:]):
            if type(val) is not int:
                raise Trap(f"pc {pc}: non-integer operand")
            if (kind == "w" and val not in WIDTHS or kind == "r" and not 0 <= val < k
                    or kind == "s" and not 0 <= val < slots):
                raise Trap(f"pc {pc}: {kind} operand {val} out of range")
            if kind == "i":
                if val != nxt:
                    raise Trap(f"pc {pc}: ARG indices must be consecutive")
                nxt += 1
        if (op == "RET") != (pc == len(code) - 1):
            raise Trap(f"pc {pc}: expected one terminal RET")
    return nxt


def execute(image, arguments, trace=False):
    count = check(image)
    if len(arguments) != count or any(type(x) is not int for x in arguments):
        raise Trap(f"expected {count} integer arguments")
    registers = [None] * image["registers"]
    stack = [None] * image["slots"]
    events = []

    def read(store, idx, label):
        if store[idx] is None:
            raise Trap(f"pc {pc}: uninitialized {label}{idx}")
        return store[idx]

    for pc, row in enumerate(image["code"]):
        op, *args = row
        if op == "LD":
            dst, slot = args
            registers[dst] = read(stack, slot, "s")
        elif op == "ST":
            slot, src = args
            stack[slot] = read(registers, src, "r")
        elif op == "RET":
            width, src = args
            value = read(registers, src, "r") & ((1 << width) - 1)
            if value & (1 << (width - 1)):
                value -= 1 << width
        else:
            width, dst, *srcs = args
            if op == "ARG":
                word = arguments[srcs[0]]
            elif op == "IMM":
                word = srcs[0]
            else:
                a, b = (read(registers, src, "r") for src in srcs)
                if op == "ADD":
                    word = a + b
                elif op == "SUB":
                    word = a - b
                elif op == "MUL":
                    word = a * b
                elif op == "AND":
                    word = a & b
                elif op == "XOR":
                    word = a ^ b
                else:
                    word = a | b
            registers[dst] = word & ((1 << width) - 1)
        if trace:
            events.append({"pc": pc, "reg": registers.copy(), "stack": stack.copy()})
    return value, events


def pressure(image):
    """Count distinct physical registers that must coexist at each PC phase."""
    live, touched = set(), set()
    peak = 0
    for op, *args in reversed(image["code"]):
        if op == "LD":
            written, reads = {args[0]}, set()
        elif op == "ST" or op == "RET":
            written, reads = set(), {args[1]}
        elif op in ("ARG", "IMM"):
            written, reads = {args[1]}, set()
        else:
            written, reads = {args[1]}, set(args[2:])
        touched |= reads | written
        peak = max(peak, len(live | written))
        live = (live - written) | reads
        peak = max(peak, len(live))
    counts = Counter(row[0] for row in image["code"])
    return {"peak_registers": peak, "referenced_registers": sorted(touched),
            "loads": counts["LD"], "stores": counts["ST"], "instructions": len(image["code"])}
