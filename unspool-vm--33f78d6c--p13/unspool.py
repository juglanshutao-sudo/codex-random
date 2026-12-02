"""Unspool: a bytecode assembler, reversible integer VM and headless debugger."""
import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import re
import struct
import sys


class AssemblyError(ValueError):
    pass


class Fault(ValueError):
    pass


LOW, HIGH = -(2**31), 2**31 - 1
WORD = struct.Struct(">BH")
NAMES = "PUSH DUP SWAP DROP ADD SUB MUL DIV LOAD STORE JMP JZ READ EMIT HALT".split()
OPCODE = {name: index for index, name in enumerate(NAMES)}
SYMBOL = r"[A-Za-z_][A-Za-z_0-9]*"
HAS_ARG = {"PUSH", "LOAD", "STORE", "JMP", "JZ"}
ARITY = {"DUP": 1, "DROP": 1, "SWAP": 2, "ADD": 2, "SUB": 2, "MUL": 2,
         "DIV": 2, "STORE": 1, "JZ": 1, "EMIT": 1}


def integer(token):
    if not re.fullmatch(r"[+-]?[0-9]+", token):
        raise ValueError("expected a signed 32-bit decimal integer")
    digits = token.lstrip("+-").lstrip("0") or "0"
    if len(digits) > 10:
        raise ValueError("integer outside int32 range")
    n = int(digits) * (-1 if token.startswith("-") else 1)
    if not LOW <= n <= HIGH:
        raise ValueError("integer outside int32 range")
    return n


@dataclass(frozen=True)
class Program:
    code: bytes
    constants: tuple
    cells: tuple
    lines: tuple
    source: tuple

    def decode(self, pc):
        opcode, arg = WORD.unpack_from(self.code, pc * WORD.size)
        return NAMES[opcode], arg

    def instruction(self, pc):
        return dict(pc=pc, line=self.lines[pc], source=self.source[pc],
                    bytecode=self.code[pc*3:pc*3+3].hex(" "))


def assemble(source):
    labels, rows = {}, []
    for n, raw in enumerate(source.splitlines(), 1):
        text = raw.partition("#")[0].strip()
        label = re.match(rf"^({SYMBOL})\s*:\s*", text)
        if label:
            name = label[1]
            if name in labels:
                raise AssemblyError(f"line {n}: duplicate label {name!r}")
            labels[name] = len(rows)
            text = text[label.end():]
        if text:
            if len(rows) == 65536:
                raise AssemblyError(f"line {n}: program exceeds 65536 words")
            rows.append((n, text))
    constants, cells, code = {}, {}, bytearray()
    for n, text in rows:
        op, *args = text.split()
        op = op.upper()
        try:
            if op not in OPCODE:
                raise ValueError(f"unknown opcode {op!r}")
            if len(args) != int(op in HAS_ARG):
                raise ValueError(f"{op} expects {int(op in HAS_ARG)} operand(s)")
            arg = 0
            if op == "PUSH":
                value = integer(args[0])
                arg = constants.setdefault(value, len(constants))
            if op in {"LOAD", "STORE"}:
                if not re.fullmatch(SYMBOL, args[0]):
                    raise ValueError("invalid cell name")
                arg = cells.setdefault(args[0], len(cells))
            if op in {"JMP", "JZ"}:
                if args[0] not in labels or labels[args[0]] >= len(rows):
                    raise ValueError(f"undefined or empty target {args[0]!r}")
                arg = labels[args[0]]
        except ValueError as exc:
            raise AssemblyError(f"line {n}: {exc}") from None
        code.extend(WORD.pack(OPCODE[op], arg))
    return Program(bytes(code), tuple(constants), tuple(cells), tuple(n for n, _ in rows),
                   tuple(text for _, text in rows))


@dataclass(frozen=True, slots=True)
class CellWrite:
    name: str
    old: int | None
    new: int


@dataclass(frozen=True, slots=True)
class Edit:
    pc: int
    next_pc: int
    removed: tuple = ()
    added: tuple = ()
    cell: CellWrite | None = None
    emitted: int | None = None
    read: bool = False
    stop: bool = False


class Machine:
    def __init__(self, program, inputs=()):
        self.program = program
        self.inputs = tuple(inputs)
        if any(type(i) is not int or not LOW <= i <= HIGH for i in self.inputs):
            raise ValueError("input must contain signed 32-bit integers")
        self.pc = self.cursor = self.position = 0
        self.stack, self.output, self.history = [], [], []
        self.memory = {}
        self.halted = False

    def state(self):
        return dict(pc=self.pc, cursor=self.cursor, stack=self.stack.copy(),
                    memory=self.memory.copy(), output=self.output.copy(), halted=self.halted)

    def _plan(self):
        if self.halted:
            raise Fault("halted")
        if self.pc == len(self.program.lines):
            raise Fault("end of program: missing HALT")
        op, arg = self.program.decode(self.pc)
        count = ARITY.get(op, 0)
        if len(self.stack) < count:
            raise Fault(f"stack underflow: {op} needs {count}")
        removed = tuple(self.stack[-count:]) if count else ()
        added, cell, emitted = (), None, None
        target = self.pc + 1
        if op == "PUSH":
            added = (self.program.constants[arg],)
        elif op == "DUP":
            added = removed * 2
        elif op == "SWAP":
            added = removed[::-1]
        elif op in {"ADD", "SUB", "MUL", "DIV"}:
            a, b = removed
            if op == "ADD":
                value = a + b
            elif op == "SUB":
                value = a - b
            elif op == "MUL":
                value = a * b
            else:
                if b == 0:
                    raise Fault("division by zero")
                value = (abs(a) // abs(b)) * (-1 if (a < 0) != (b < 0) else 1)
            if not LOW <= value <= HIGH:
                raise Fault("integer overflow")
            added = (value,)
        elif op == "LOAD":
            name = self.program.cells[arg]
            if name not in self.memory:
                raise Fault(f"uninitialized cell {name!r}")
            added = (self.memory[name],)
        elif op == "STORE":
            name = self.program.cells[arg]
            cell = CellWrite(name, self.memory.get(name), removed[0])
        elif op == "READ":
            if self.cursor == len(self.inputs):
                raise Fault("input exhausted")
            added = (self.inputs[self.cursor],)
        elif op == "EMIT":
            emitted = removed[0]
        elif op == "JMP" or (op == "JZ" and removed[0] == 0):
            target = arg
        return Edit(self.pc, target, removed, added, cell, emitted, op == "READ", op == "HALT")

    def _apply(self, edit, forward):
        removed, added = (edit.removed, edit.added) if forward else (edit.added, edit.removed)
        if removed:
            del self.stack[-len(removed):]
        self.stack.extend(added)
        if edit.cell:
            value = edit.cell.new if forward else edit.cell.old
            if value is None:
                del self.memory[edit.cell.name]
            else:
                self.memory[edit.cell.name] = value
        if edit.emitted is not None:
            if forward:
                self.output.append(edit.emitted)
            else:
                self.output.pop()
        direction = 1 if forward else -1
        self.cursor += direction * edit.read
        self.pc = edit.next_pc if forward else edit.pc
        self.halted = forward and edit.stop
        self.position += direction

    def step(self):
        if self.position < len(self.history):
            return self.replay()
        edit = self._plan()
        self._apply(edit, True)
        self.history.append(edit)
        return edit

    def back(self):
        if not self.position:
            raise Fault("at beginning of history")
        edit = self.history[self.position - 1]
        self._apply(edit, False)
        return edit

    def replay(self):
        if self.position == len(self.history):
            raise Fault("at end of recorded history")
        edit = self.history[self.position]
        self._apply(edit, True)
        return edit


HELP = {"step [n]": "execute or replay n instructions", "back [n]": "undo n instructions",
        "replay [n]": "redo n recorded instructions", "run [limit]": "run to HALT within budget",
        "rewind store NAME | emit | read": "stop immediately before the previous matching event",
        "state": "inspect stack, memory and I/O tapes", "list": "show assembly and encoded bytes",
        "history [n]": "show last n executed instructions", "quit": "end this session"}


def dispatch(vm, command):
    fields = command.split()
    name, args = fields[0], fields[1:]
    if name == "rewind":
        if args == ["emit"]:
            matches = lambda edit: edit.emitted is not None
        elif args == ["read"]:
            matches = lambda edit: edit.read
        elif len(args) == 2 and args[0] == "store" and re.fullmatch(SYMBOL, args[1]):
            matches = lambda edit: edit.cell is not None and edit.cell.name == args[1]
        else:
            raise Fault("expected rewind store NAME, rewind read, or rewind emit")
        for index in range(vm.position - 1, -1, -1):
            edit = vm.history[index]
            if matches(edit):
                while vm.position > index:
                    vm.back()
                return {"matched": dict(step=index + 1, **vm.program.instruction(edit.pc))}
        raise Fault("no matching event in the executed prefix")
    numeric = {"step", "back", "replay", "history", "run"}
    if name not in numeric | {"state", "list", "help", "quit"}:
        raise Fault(f"unknown debugger command {name!r}; try help")
    if len(args) > int(name in numeric):
        raise Fault(f"wrong number of arguments for {name}")
    count = integer(args[0]) if args else {"history": 8, "run": 10000}.get(name, 1)
    if count <= 0:
        raise Fault("count must be positive")
    extra = {}
    if name in {"back", "replay"}:
        available = vm.position if name == "back" else len(vm.history) - vm.position
        if count > available:
            raise Fault(f"{name} exceeds available history ({available})")
        action = vm.back if name == "back" else vm.replay
        for _ in range(count):
            action()
    elif name in {"step", "run"}:
        for _ in range(count):
            if name == "run" and vm.halted:
                break
            vm.step()
        if name == "run" and not vm.halted:
            raise Fault(f"instruction budget {count} exhausted")
    elif name == "history":
        rows = []
        start = max(0, vm.position - count)
        for i in range(start, vm.position):
            e = vm.history[i]
            row = dict(step=i+1, **vm.program.instruction(e.pc), next_pc=e.next_pc,
                       pop=list(e.removed), push=list(e.added))
            if e.cell:
                row["write"] = [e.cell.name, e.cell.old, e.cell.new]
            if e.read:
                row["read"] = e.added[0]
            if e.emitted is not None:
                row["emit"] = e.emitted
            rows.append(row)
        extra["history"] = rows
    elif name == "list":
        extra["instructions"] = [vm.program.instruction(i) for i in range(len(vm.program.lines))]
    elif name == "help":
        extra["commands"] = HELP
    return extra


def session(vm, commands, interactive=False):
    def event(command, **details):
        row = dict(command=command, position=vm.position, recorded=len(vm.history), state=vm.state())
        if not vm.halted and vm.pc < len(vm.program.lines):
            row["next"] = vm.program.instruction(vm.pc)
        print(json.dumps(dict(row, **details), ensure_ascii=False), flush=True)

    if interactive:
        print("Unspool  ·  help for commands", file=sys.stderr)
    while True:
        if interactive:
            print("unspool> ", end="", file=sys.stderr, flush=True)
        raw = next(commands, None)
        if raw is None:
            return 0
        command = raw.partition("#")[0].strip()
        if not command:
            continue
        try:
            details = dispatch(vm, command)
        except ValueError as exc:
            event(command, error=str(exc))
            print(f"pc {vm.pc}: {exc}", file=sys.stderr)
            if interactive:
                continue
            return 2
        event(command, **details)
        if command == "quit":
            return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("program", type=Path, help="UTF-8 assembly source (.us)")
    parser.add_argument("--input", action="append", type=integer, default=[], metavar="INT",
                        help="append an integer to the VM input tape (repeatable)")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--script", type=Path, help="UTF-8 debugger commands, one per line")
    mode.add_argument("--run", action="store_true", help="run until HALT (10000-instruction budget)")
    args = parser.parse_args()
    try:
        vm = Machine(assemble(args.program.read_text(encoding="utf-8")), args.input)
        if args.run:
            return session(vm, iter(["run"]))
        if args.script:
            with args.script.open(encoding="utf-8") as commands:
                return session(vm, commands)
        return session(vm, sys.stdin, sys.stdin.isatty())
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"unspool: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
