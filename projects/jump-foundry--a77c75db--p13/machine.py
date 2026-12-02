"""Decode standalone byte streams. No assembler imports, symbols, or IR."""
from dataclasses import dataclass


class BytecodeError(ValueError):
    pass


class MachineError(ValueError):
    pass


@dataclass(frozen=True)
class Decoded:
    pc: int
    size: int
    name: str
    operand: int | None = None
    target: int | None = None


@dataclass(frozen=True)
class Step:
    pc: int
    name: str
    before: int
    after: int
    next_pc: int | None


@dataclass
class Result:
    acc: int
    output: list[int]
    steps: int
    trace: list[Step]


def decode(data):
    if not 1 <= len(data) <= 65536:
        raise BytecodeError("image must contain 1..65536 bytes")
    decoded = []
    pc = 0
    # Operand count is explicit here so writer width and PC-base bugs can be caught.
    table = {
        0x00: ("nop", 0), 0x10: ("set", 1), 0x11: ("add", 1), 0x20: ("out", 0),
        0x30: ("jmp", 1), 0x31: ("jmp", 2), 0x32: ("jz", 1),
        0x33: ("jz", 2), 0x34: ("jnz", 1), 0x35: ("jnz", 2), 0xFF: ("halt", 0)
    }
    while pc < len(data):
        opcode = data[pc]
        if opcode not in table:
            raise BytecodeError(f"byte {pc}: unknown opcode 0x{opcode:02x}")
        name, count = table[opcode]
        end = pc + count + 1
        if end > len(data):
            raise BytecodeError(f"byte {pc}: truncated {name} operand")
        value = int.from_bytes(data[pc + 1:end], "little", signed=True) if count else None
        target = end + value if name in ("jmp", "jz", "jnz") else None
        decoded.append(Decoded(pc, count + 1, name, value, target))
        pc = end
    starts = {ins.pc for ins in decoded}
    for ins in decoded:
        if ins.target is not None and ins.target not in starts:
            raise BytecodeError(f"byte {ins.pc}: target {ins.target} is not an instruction boundary")
    return decoded


def execute(data, limit=10000, *, trace=True):
    if limit < 1:
        raise MachineError("step limit must be positive")
    instructions = {ins.pc: ins for ins in decode(data)}
    pc = acc = 0
    output, history = [], []
    for count in range(1, limit + 1):
        ins = instructions[pc]
        before = acc
        next_pc = pc + ins.size
        if ins.name == "halt":
            next_pc = None
        elif ins.name == "set":
            acc = ins.operand
        elif ins.name == "add":
            acc += ins.operand
        elif ins.name == "out":
            output.append(acc)
        elif (ins.name == "jmp" or ins.name == "jz" and acc == 0
              or ins.name == "jnz" and acc != 0):
            next_pc = ins.target
        if trace:
            history.append(Step(pc, ins.name, before, acc, next_pc))
        if next_pc is None:
            return Result(acc, output, count, history)
        if next_pc == len(data):
            raise MachineError(f"execution fell off image at byte {next_pc}")
        pc = next_pc
    raise MachineError(f"step limit {limit} reached at byte {pc}")
