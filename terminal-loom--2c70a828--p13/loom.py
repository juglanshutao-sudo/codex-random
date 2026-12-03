"""Compile and expand the byte-oriented terminfo parameter language."""
from dataclasses import dataclass
import operator
import re


class Fault(ValueError):
    def __init__(self, offset, msg):
        super().__init__(f"byte {offset}: {msg}")
        self.offset = offset


@dataclass
class Instruction:
    offset: int
    end: int
    op: str
    arg: object = None


FORMAT = re.compile(rb"%(:?)([-+# 0]*)([0-9]*)(?:\.([0-9]*))?([doxXsc])")
MAX_PROGRAM = 65536
MAX_FIELD = 4096
MAX_OUTPUT = 1048576
BINARY = {
    "+": operator.add, "-": operator.sub, "*": operator.mul, "&": operator.and_,
    "|": operator.or_, "^": operator.xor, "=": operator.eq, ">": operator.gt,
    "<": operator.lt, "A": lambda a, b: bool(a and b), "O": lambda a, b: bool(a or b),
}


def compile_program(source):
    if len(source) > MAX_PROGRAM:
        raise Fault(0, "program exceeds 65536 bytes")
    code, blocks = [], []
    i = 0
    while i < len(source):
        start = i
        arg = None
        if source[i] != 37:
            end = source.find(b"%", i)
            i = len(source) if end < 0 else end
            op, arg = "literal", source[start:i]
        else:
            i += 1
            if i == len(source):
                raise Fault(start, "unfinished %")
            op = chr(source[i])
            i += 1
            if op in "pPg":
                permitted = b"123456789" if op == "p" else b"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
                if i == len(source) or source[i] not in permitted:
                    raise Fault(start, f"invalid %{op} operand")
                arg = chr(source[i])
                i += 1
            elif op == "{":
                match = re.match(rb"-?[0-9]{1,11}\}", source[i:i + 13])
                if not match:
                    raise Fault(start, "invalid integer constant")
                arg = int(match[0][:-1])
                if not -(2**31) <= arg < 2**31:
                    raise Fault(start, "integer outside signed 32-bit range")
                i += len(match[0])
            elif op == "'":
                if i + 1 >= len(source) or source[i + 1] != 39:
                    raise Fault(start, "expected one quoted byte")
                arg = source[i]
                i += 2
            elif op == "?":
                blocks.append({"offset": start, "phase": "condition", "no": None, "exits": []})
            elif op in "te;":
                if not blocks:
                    raise Fault(start, f"unmatched %{op}")
                block = blocks[-1]
                if op == "t":
                    if block["phase"] == "then":
                        raise Fault(start, "unexpected %t")
                    block.update(phase="then", no=len(code))
                elif op == "e":
                    if block["phase"] != "then":
                        raise Fault(start, "unexpected %e")
                    code[block["no"]].arg = len(code) + 1
                    block["exits"].append(len(code))
                    block.update(phase="else", no=None)
                else:
                    if block["phase"] == "condition":
                        raise Fault(start, "missing %t")
                    if block["no"] is not None:
                        code[block["no"]].arg = len(code)
                    for index in block["exits"]:
                        code[index].arg = len(code)
                    blocks.pop()
            elif op in "+-" or op in BINARY or op in "i!~lm/%":
                # A leading +/- denotes arithmetic. printf flags need the ':' marker.
                pass
            else:
                match = FORMAT.match(source, start)
                if not match:
                    raise Fault(start, f"unsupported directive %{op}")
                for field in match.group(3, 4):
                    if field and (len(field) > 5 or int(field) > MAX_FIELD):
                        raise Fault(start, "format field exceeds 4096")
                op, arg, i = "format", match[0].replace(b"%:", b"%", 1), match.end()
        code.append(Instruction(start, i, op, arg))
    if blocks:
        raise Fault(blocks[-1]["offset"], "unterminated %? conditional")
    return code


def signed(value):
    return (int(value) + 2**31) % 2**32 - 2**31


def show(value):
    return {"bytes": value.hex()} if isinstance(value, bytes) else value


def number(value, offset):
    if type(value) is not int:
        raise Fault(offset, "expected integer on stack")
    return value


def formatted(fmt, value, offset):
    kind = fmt[-1:]
    if kind == b"s":
        if not isinstance(value, bytes):
            raise Fault(offset, "expected bytes for %s")
    else:
        value = number(value, offset)
        if kind in (b"x", b"X", b"o"):
            value %= 2**32
        if kind == b"c":
            if not 0 <= value <= 255:
                raise Fault(offset, "%c requires a byte in 0..255")
            value = value or 128   # ncurses maps NUL to 0x80.
    if kind in (b"d", b"o", b"x", b"X"):
        # C printf differs from Python percent formatting for octal prefix,
        # precision zero, and the precedence of precision over zero padding.
        return format_integer(fmt, value)
    try:
        return fmt % value
    except (ValueError, TypeError, OverflowError) as exc:
        raise Fault(offset, f"invalid format {fmt!r}") from exc


def format_integer(fmt, value):
    _, flags, width, precision, conversion = FORMAT.fullmatch(fmt).groups()
    size = int(width or 0)
    digits = format(abs(value), {b"d": "d", b"o": "o", b"x": "x", b"X": "X"}[conversion])
    if precision is not None:
        minimum = int(precision or 0)
        digits = "" if minimum == 0 and value == 0 else digits.rjust(minimum, "0")
    prefix = ""
    if conversion == b"d":
        prefix = "-" if value < 0 else "+" if b"+" in flags else " " if b" " in flags else ""
    elif b"#" in flags:
        if conversion == b"o" and not digits.startswith("0"):
            prefix = "0"
        elif conversion in (b"x", b"X") and value:
            prefix = "0" + conversion.decode()
    if b"0" in flags and precision is None and b"-" not in flags:
        digits = digits.rjust(max(0, size - len(prefix)), "0")
    body = prefix + digits
    return (body.ljust(size) if b"-" in flags else body.rjust(size)).encode()


def expand(source, params=(), observe=None, context=None):
    """Expand one program. An optional dict carries committed uppercase variables."""
    code = compile_program(source)
    if len(params) > 9 or any(type(p) not in (bytes, int) for p in params):
        raise Fault(0, "expected at most nine int or bytes parameters")
    if any(type(p) is int and not -(2**31) <= p < 2**31 for p in params):
        raise Fault(0, "parameter outside signed 32-bit range")
    params = list(params) + [0] * (9 - len(params))
    variables = {} if context is None else {k: v for k, v in context.items() if k.isupper()}
    stack, output = [], bytearray()
    increased = False
    pc = 0
    while pc < len(code):
        ins = code[pc]
        op, arg, offset = ins.op, ins.arg, ins.offset
        next_pc = pc + 1
        before = list(stack) if observe else None
        chunk = b""

        def pop():
            if not stack:
                raise Fault(offset, f"stack underflow at %{op}")
            return stack.pop()

        if op == "literal":
            chunk = arg
        elif op == "%":
            chunk = b"%"
        elif op == "p":
            stack.append(params[int(arg) - 1])
        elif op in ("{", "'"):
            stack.append(arg)
        elif op == "P":
            variables[arg] = pop()
        elif op == "g":
            stack.append(variables.get(arg, 0))
        elif op == "i":
            if not increased:
                for n in (0, 1):
                    if type(params[n]) is int:
                        params[n] = signed(params[n] + 1)
                increased = True
        elif op in BINARY or op in ("/", "m"):
            right, left = number(pop(), offset), number(pop(), offset)
            if op in ("/", "m"):
                quotient = (abs(left) // abs(right)) * (-1 if (left < 0) != (right < 0) else 1) if right else 0
                value = quotient if op == "/" else left - quotient * right if right else 0
            else:
                value = BINARY[op](left, right)
            stack.append(signed(value))
        elif op in ("!", "~"):
            value = number(pop(), offset)
            stack.append(int(not value) if op == "!" else signed(~value))
        elif op == "l":
            value = pop()
            if not isinstance(value, bytes):
                raise Fault(offset, "expected bytes for %l")
            stack.append(len(value))
        elif op == "t":
            if not number(pop(), offset):
                next_pc = arg
        elif op == "e":
            next_pc = arg
        elif op == "format":
            chunk = formatted(arg, pop(), offset)
        if len(output) + len(chunk) > MAX_OUTPUT:
            raise Fault(offset, "output exceeds 1 MiB")
        output.extend(chunk)
        if observe:
            observe({"offset": offset, "source": source[offset:ins.end].hex(),
                     "op": op, "before": [show(v) for v in before],
                     "after": [show(v) for v in stack], "emitted": chunk.hex(),
                     "next": code[next_pc].offset if next_pc < len(code) else len(source)})
        pc = next_pc
    if context is not None:
        context.update({k: v for k, v in variables.items() if k.isupper()})
    return bytes(output)
