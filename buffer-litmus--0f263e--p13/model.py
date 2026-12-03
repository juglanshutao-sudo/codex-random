"""Finite straight-line word memory model. Every state is immutable and hashable."""
from collections import deque
from dataclasses import dataclass
import re


def check(ok, message):
    if not ok:
        raise ValueError(message)


def name(value):
    return isinstance(value, str) and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", value)


@dataclass(frozen=True)
class Program:
    addresses: tuple
    registers: tuple
    threads: tuple
    initial: tuple


def compile_program(doc):
    check(isinstance(doc, dict) and set(doc) == {"memory", "threads"},
          "program requires exactly memory and threads")
    memory, code = doc["memory"], doc["threads"]
    check(isinstance(memory, dict) and all(name(k) and type(v) is int for k, v in memory.items()),
          "memory must map identifiers to integer initial values")
    check(isinstance(code, list) and code, "threads must be a nonempty array")
    addresses = tuple(sorted(memory))
    registers, threads = [], []
    for tid, body in enumerate(code):
        check(isinstance(body, list), f"T{tid}: expected an instruction array")
        instructions = []
        for pc, op in enumerate(body):
            where = f"T{tid} instruction {pc + 1}"
            if op == ["fence"]:
                instructions.append(("fence",))
                continue
            check(isinstance(op, list) and len(op) == 3 and op[0] in ("read", "write"),
                  f"{where}: expected [read, address, register], [write, address, integer] or [fence]")
            kind, address, arg = op
            check(name(address) and address in memory, f"{where}: unknown memory address {address!r}")
            if kind == "read":
                check(name(arg), f"{where}: invalid register")
                reg = f"T{tid}.{arg}"
                if reg not in registers:
                    registers.append(reg)
                arg = registers.index(reg)
            else:
                check(type(arg) is int, f"{where}: write requires an integer")
            instructions.append((kind, addresses.index(address), arg))
        threads.append(tuple(instructions))
    return Program(addresses, tuple(registers), tuple(threads), tuple(memory[k] for k in addresses))


@dataclass(frozen=True)
class State:
    pc: tuple
    memory: tuple
    registers: tuple
    buffers: tuple

    def done(self, prog):
        return self.pc == tuple(map(len, prog.threads)) and not any(self.buffers)


def start(prog):
    n = len(prog.threads)
    return State((0,) * n, prog.initial, (None,) * len(prog.registers), ((),) * n)


def put(values, key, value):
    return values[:key] + (value,) + values[key + 1:]


def edges(prog, model, s):
    check(model in ("SC", "TSO"), "model must be SC or TSO")
    for tid, code in enumerate(prog.threads):
        buf = s.buffers[tid]
        if buf:
            addr, value = buf[0]
            yield ("flush", tid), State(s.pc, put(s.memory, addr, value), s.registers,
                                       put(s.buffers, tid, buf[1:])), f"publish {prog.addresses[addr]}={value} from FIFO head"
        if s.pc[tid] == len(code):
            continue
        op = code[s.pc[tid]]
        kind = op[0]
        memory, registers, buffers = s.memory, s.registers, s.buffers
        if kind == "fence":
            if buf:
                continue
            effect = "fence passes with empty local buffer"
        else:
            _, addr, arg = op
            label = prog.addresses[addr]
            if kind == "write":
                if model == "TSO":
                    buffers = put(buffers, tid, buf + ((addr, arg),))
                    effect = f"enqueue {label}={arg}"
                else:
                    memory = put(memory, addr, arg)
                    effect = f"publish {label}={arg}"
            else:
                value, source = memory[addr], "shared memory"
                for address, pending in reversed(buf):
                    if address == addr:
                        value, source = pending, "own buffer"
                        break
                registers = put(registers, arg, value)
                effect = f"read {label}={value} from {source} into {prog.registers[arg]}"
        pc = put(s.pc, tid, s.pc[tid] + 1)
        yield ("issue", tid), State(pc, memory, registers, buffers), effect


@dataclass
class Search:
    parents: dict
    outcomes: dict
    complete: bool

    def path(self, outcome):
        state = self.outcomes[outcome]
        result = []
        while self.parents[state] is not None:
            state, action = self.parents[state]
            result.append(list(action))
        return result[::-1]


def explore(prog, model, limit):
    check(type(limit) is int and limit > 0, "state limit must be positive")
    first = start(prog)
    pending = deque([first])
    parents, outcomes, complete = {first: None}, {}, True
    while pending:
        s = pending.popleft()
        if s.done(prog):
            outcomes.setdefault(s.registers, s)
            continue
        for action, child, _ in edges(prog, model, s):
            if child in parents:
                continue
            if len(parents) == limit:
                complete = False
                continue
            parents[child] = s, action
            pending.append(child)
    return Search(parents, outcomes, complete)


def snapshot(prog, s):
    return {"pc": list(s.pc), "memory": dict(zip(prog.addresses, s.memory)),
            "registers": dict(zip(prog.registers, s.registers)),
            "buffers": [[[prog.addresses[a], v] for a, v in buf] for buf in s.buffers]}


def replay(receipt):
    check(isinstance(receipt, dict) and receipt.get("format") == "buffer-litmus/1",
          "unsupported witness format")
    check(set(receipt) == {"format", "program", "model", "steps", "outcome"},
          "witness must contain exactly format, program, model, steps and outcome")
    prog = compile_program(receipt["program"])
    model, steps, expected = receipt.get("model"), receipt.get("steps"), receipt.get("outcome")
    check(model in ("SC", "TSO") and isinstance(steps, list), "invalid witness model or steps")
    check(isinstance(expected, dict) and set(expected) == set(prog.registers)
          and all(type(value) is int for value in expected.values()), "invalid witness outcome")
    s = start(prog)
    frames = [{"step": 0, "effect": "initial", **snapshot(prog, s)}]
    for index, action in enumerate(steps, 1):
        check(isinstance(action, list) and len(action) == 2 and type(action[1]) is int,
              f"step {index}: invalid action")
        for enabled, child, effect in edges(prog, model, s):
            if list(enabled) == action:
                s = child
                break
        else:
            raise ValueError(f"step {index}: action {action} is disabled")
        frames.append({"step": index, "action": action, "effect": effect, **snapshot(prog, s)})
    check(s.done(prog), "incomplete witness: pending instructions or buffered writes")
    check(dict(zip(prog.registers, s.registers)) == expected, "witness outcome mismatch")
    return frames


def target_values(prog, desired):
    check(isinstance(desired, dict) and set(desired) == set(prog.registers)
          and all(type(v) is int for v in desired.values()),
          "--pick needs a JSON object with all final registers: " + ", ".join(prog.registers))
    return tuple(desired[r] for r in prog.registers)


def witness(doc, model, desired, result, target):
    return {"format": "buffer-litmus/1", "program": doc, "model": model,
            "steps": result.path(target), "outcome": desired}
