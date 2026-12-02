"""Parser, type checker and mathematical semantics of the source block."""
from dataclasses import dataclass
import operator
import re


class Invalid(ValueError):
    pass


NAME = r"%[A-Za-z_][A-Za-z_0-9]*"
TYPE = r"i(8|16|32|64)"
BINARY = {"add": operator.add, "sub": operator.sub, "mul": operator.mul,
          "xor": operator.xor, "and": operator.and_, "or": operator.or_}


@dataclass(frozen=True)
class Statement:
    name: str
    bits: int
    op: str
    args: tuple
    line: int

    def uses(self):
        return () if self.op in ("arg", "const") else self.args


def parse(source):
    if not isinstance(source, str):
        raise Invalid("source must be text")
    result, types = [], {}
    arg_count = 0
    arguments_done = False
    for line, raw in enumerate(source.splitlines(), 1):
        text = raw.partition("#")[0].strip()
        if not text:
            continue
        where = f"line {line}: "
        if result and result[-1].op == "ret":
            raise Invalid(where + "instruction after ret")
        ret = re.fullmatch(rf"ret\s+{TYPE}\s+({NAME})", text)
        if ret:
            width, arg = ret.groups()
            name, op, operands = "", "ret", (arg,)
        else:
            definition = re.fullmatch(rf"({NAME})\s*:\s*{TYPE}\s*=\s*(\w+)\s+(.+)", text)
            if not definition:
                raise Invalid(where + "expected %name:iN = opcode operands, or ret iN %name")
            name, width, op, tail = definition.groups()
            if name in types:
                raise Invalid(where + f"duplicate definition {name}")
            if op in ("arg", "const"):
                if not re.fullmatch(r"[+-]?[0-9]+", tail):
                    raise Invalid(where + "expected a decimal integer")
                operands = (int(tail),)
                if op == "arg":
                    if arguments_done or operands[0] != arg_count:
                        raise Invalid(where + f"arg must be in the opening group, numbered from 0; next {arg_count}")
                    arg_count += 1
            elif op in BINARY:
                pair = re.fullmatch(rf"({NAME})\s*,\s*({NAME})", tail)
                if not pair:
                    raise Invalid(where + "binary operation requires two %names separated by a comma")
                operands = pair.groups()
            else:
                raise Invalid(where + f"unknown opcode {op}")
        bits = int(width)
        if op not in ("arg", "const"):
            for val in operands:
                if val not in types:
                    raise Invalid(where + f"use before definition: {val}")
                if types[val] != bits:
                    raise Invalid(where + f"{val} has i{types[val]}, expected i{bits}")
        if name:
            types[name] = bits
        result.append(Statement(name, bits, op, operands, line))
        arguments_done |= op != "arg"
    if not result or result[-1].op != "ret":
        raise Invalid("missing final ret")
    return result


def interpret(block, arguments):
    if len(arguments) != sum(s.op == "arg" for s in block) or any(type(x) is not int for x in arguments):
        raise Invalid("argument count or integer type mismatch")
    values = {}
    for stmt in block:
        if stmt.op == "ret":
            return values[stmt.args[0]]
        if stmt.op == "const":
            value, = stmt.args
        elif stmt.op == "arg":
            value = arguments[stmt.args[0]]
        else:
            left, right = (values[x] for x in stmt.args)
            value = BINARY[stmt.op](left, right)
        half = 2 ** (stmt.bits - 1)
        values[stmt.name] = (value + half) % (2 * half) - half
    raise Invalid("missing return")
