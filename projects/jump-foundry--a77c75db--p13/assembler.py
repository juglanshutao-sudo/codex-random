"""Assembler and synchronous branch relaxation for the Jump Foundry ISA."""
from dataclasses import dataclass
import re


class SourceError(ValueError):
    pass


PLAIN = {"nop": 0x00, "out": 0x20, "halt": 0xFF}
IMMEDIATE = {"set": 0x10, "add": 0x11}
BRANCH = {"jmp": 0x30, "jz": 0x32, "jnz": 0x34}
LABEL = re.compile(r"[A-Za-z_][A-Za-z_0-9]*")
MAX_IMAGE = 65536


@dataclass(frozen=True)
class Instruction:
    line: int
    name: str
    operand: int | str | None


@dataclass
class Round:
    number: int
    byte_count: int
    pcs: list[int]
    symbols: dict[str, int]
    branches: list[dict]
    promoted: list[int]


@dataclass
class Image:
    code: bytes
    instructions: list[Instruction]
    symbols: dict[str, int]
    rounds: list[Round]


def parse(source):
    instructions, labels = [], {}
    for line_no, raw in enumerate(source.splitlines(), 1):
        line = raw.partition("#")[0].strip()
        if ":" in line:
            label, _, line = line.partition(":")
            label, line = label.strip(), line.strip()
            if not LABEL.fullmatch(label) or label in labels:
                raise SourceError(f"line {line_no}: invalid or duplicate label {label!r}")
            labels[label] = len(instructions)
        if not line:
            continue
        words = line.split()
        name = words[0].lower()
        if name not in PLAIN and name not in IMMEDIATE and name not in BRANCH and name != ".pad":
            raise SourceError(f"line {line_no}: unknown instruction {name!r}")
        arity = 0 if name in PLAIN else 1
        if len(words) != arity + 1:
            raise SourceError(f"line {line_no}: {name} expects {arity} operand(s)")
        operand = words[1] if arity else None
        if name in BRANCH and not LABEL.fullmatch(operand):
            raise SourceError(f"line {line_no}: expected target label")
        if name in IMMEDIATE or name == ".pad":
            if not re.fullmatch(r"[+-]?[0-9]{1,5}", operand):
                raise SourceError(f"line {line_no}: expected a decimal integer of at most five digits")
            operand = int(operand)
            low, high = (1, 65535) if name == ".pad" else (-128, 127)
            if not low <= operand <= high:
                raise SourceError(f"line {line_no}: {name} operand outside [{low}, {high}]")
        instructions.append(Instruction(line_no, name, operand))
    if not instructions:
        raise SourceError("empty program")
    for label, index in labels.items():
        if index == len(instructions):
            raise SourceError(f"label {label!r} at end has no instruction")
    for ins in instructions:
        if ins.name in BRANCH and ins.operand not in labels:
            raise SourceError(f"line {ins.line}: undefined label {ins.operand!r}")
    return instructions, labels


def assemble(source, all_long=False):
    instructions, labels = parse(source)
    sizes, jumps = [], []
    for index, ins in enumerate(instructions):
        if ins.name in BRANCH:
            jumps.append(index)
            sizes.append(3 if all_long else 2)
        elif ins.name == ".pad":
            sizes.append(ins.operand)
        else:
            sizes.append(2 if ins.name in IMMEDIATE else 1)

    rounds = []
    while True:
        pcs = []
        pc = 0
        for size in sizes:
            pcs.append(pc)
            pc += size
        if pc > MAX_IMAGE:
            raise SourceError(f"image exceeds {MAX_IMAGE} bytes")
        symbols = {name: pcs[index] for name, index in labels.items()}
        decisions, grow = [], []
        for index in jumps:
            ins = instructions[index]
            target = symbols[ins.operand]
            delta = target - (pcs[index] + sizes[index])
            if sizes[index] == 2 and not -128 <= delta <= 127:
                grow.append(index)
            if sizes[index] == 3 and not -32768 <= delta <= 32767:
                raise SourceError(f"line {ins.line}: {delta:+d} exceeds signed 16-bit displacement")
            decisions.append(dict(line=ins.line, pc=pcs[index], width=sizes[index],
                                  label=ins.operand, target=target, delta=delta))
        rounds.append(Round(len(rounds) + 1, pc, pcs, symbols, decisions,
                            [instructions[i].line for i in grow]))
        if not grow:
            break
        for index in grow:
            sizes[index] = 3

    code = bytearray()
    for index, ins in enumerate(instructions):
        if ins.name in PLAIN:
            code.append(PLAIN[ins.name])
        elif ins.name in IMMEDIATE:
            code.extend([IMMEDIATE[ins.name], ins.operand & 0xFF])
        elif ins.name == ".pad":
            code.extend(bytes(ins.operand))
        else:
            wide = sizes[index] == 3
            code.append(BRANCH[ins.name] + wide)
            delta = symbols[ins.operand] - (pcs[index] + sizes[index])
            code.extend(delta.to_bytes(sizes[index] - 1, "little", signed=True))
    return Image(bytes(code), instructions, symbols, rounds)
