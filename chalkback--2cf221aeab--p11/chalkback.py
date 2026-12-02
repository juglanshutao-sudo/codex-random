"""Chalkback: a deterministic, reversible classroom stack machine."""
import argparse
import hashlib
import json
from itertools import zip_longest
import os
from collections import deque
from dataclasses import dataclass
from pathlib import Path
import re
import sys
import tempfile

NAME = re.compile(r"[A-Za-z_][A-Za-z_0-9]*\Z")
BINARY = {"add", "sub", "mul", "div", "eq", "lt"}
NULLARY = BINARY | {"dup", "drop", "print", "halt"}
UNARY = {"push", "load", "store", "jmp", "jz"}
MAX_STEPS = 1_000_000
MAX_INT = 2**63 - 1
MIN_INT = -2**63


class Fault(ValueError):
    pass


def bounded_int(n):
    if not MIN_INT <= n <= MAX_INT:
        raise Fault("signed 64-bit overflow")
    return n


def compile_source(source):
    code, labels = [], {}
    for line, raw in enumerate(source.splitlines(), 1):
        words = raw.split("#", 1)[0].split()
        if words and words[0].endswith(":"):
            label = words.pop(0)[:-1]
            if not NAME.fullmatch(label) or label in labels:
                raise Fault(f"line {line}: invalid or duplicate label {label}")
            labels[label] = len(code)
        if not words:
            continue
        op = words[0]
        if not ((op in NULLARY and len(words) == 1) or
                (op in UNARY and len(words) == 2)):
            raise Fault(f"line {line}: unknown instruction or wrong operand count")
        arg = words[1] if op in UNARY else None
        if op == "push":
            if not re.fullmatch(r"[+-]?[0-9]{1,19}", arg):
                raise Fault(f"line {line}: expected 64-bit integer")
            arg = bounded_int(int(arg))
        elif arg is not None and not NAME.fullmatch(arg):
            raise Fault(f"line {line}: invalid name {arg}")
        code.append((line, op, arg))
    if not code:
        raise Fault("empty program")
    for line, op, arg in code:
        if op in ("jmp", "jz") and labels.get(arg, len(code)) >= len(code):
            raise Fault(f"line {line}: missing or empty destination {arg}")
    return code, labels


def compact(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)


@dataclass
class Delta:
    pc: int
    removed: list
    pushed: int
    binding: tuple | None
    printed: bool
    digest: bytes


class VM:
    def __init__(self, source, history=128):
        if not 0 <= history <= MAX_STEPS:
            raise Fault("history outside 0..1000000")
        self.source = source
        self.code, self.labels = compile_source(source)
        self.stack, self.output, self.env = [], [], {}
        self.history = deque(maxlen=history)
        self.pc = self.steps = 0
        self.halted = False
        self.digest = hashlib.sha256(source.encode()).digest()

    def state(self):
        return {"pc": self.pc, "steps": self.steps, "halted": self.halted,
                "stack": list(self.stack), "output": list(self.output), "variables": dict(self.env)}

    def step(self):
        if self.halted:
            raise Fault("already halted")
        if self.steps >= MAX_STEPS:
            raise Fault("session step limit reached")
        line, op, arg = self.code[self.pc]
        pc = self.pc + 1
        take = 2 if op in BINARY else int(op in {"dup", "drop", "print", "store", "jz"})
        if len(self.stack) < take:
            raise Fault(f"line {line}: stack underflow")
        removed = self.stack[-take:] if take else []
        add, binding, changed = [], None, None
        if op in BINARY:
            a, b = removed
            if op == "add":
                c = a + b
            elif op == "sub":
                c = a - b
            elif op == "mul":
                c = a * b
            elif op == "div":
                if not b:
                    raise Fault(f"line {line}: division by zero")
                c = a // b
            elif op == "eq":
                c = int(a == b)
            else:
                c = int(a < b)
            add = [bounded_int(c)]
        elif op == "push":
            add = [arg]
        elif op == "load":
            if arg not in self.env:
                raise Fault(f"line {line}: undefined {arg}")
            add = [self.env[arg]]
        elif op == "store":
            binding = (arg, self.env.get(arg))
            if binding[1] != removed[0]:
                changed = arg
        elif op == "dup":
            add = removed * 2
        elif op == "jmp" or (op == "jz" and removed[0] == 0):
            pc = self.labels[arg]
        elif op == "halt":
            pc = self.pc
        if pc >= len(self.code):
            raise Fault(f"line {line}: fallthrough past program (missing halt?)")
        self.history.append(Delta(self.pc, removed, len(add), binding, op == "print", self.digest))
        if take:
            del self.stack[-take:]
        self.stack.extend(add)
        if op == "store":
            self.env[arg] = removed[0]
        elif op == "print":
            self.output.append(removed[0])
        event = [self.pc, pc, removed, add]
        self.digest = hashlib.sha256(self.digest + compact(event).encode()).digest()
        self.pc, self.halted = pc, op == "halt"
        self.steps += 1
        return changed

    def back(self, count=1):
        if count < 1 or count > len(self.history):
            raise Fault(f"can reverse 1..{len(self.history)} steps at current position")
        for _ in range(count):
            d = self.history.pop()
            if d.pushed:
                del self.stack[-d.pushed:]
            self.stack.extend(d.removed)
            if d.binding:
                key, old = d.binding
                if old is None:
                    del self.env[key]
                else:
                    self.env[key] = old
            if d.printed:
                self.output.pop()
            self.digest, self.pc, self.halted = d.digest, d.pc, False
            self.steps -= 1

    def reverse_watch(self, name):
        for count, delta in enumerate(reversed(self.history), 1):
            if delta.binding and delta.binding[0] == name and delta.binding[1] != delta.removed[0]:
                self.back(count)
                return
        first = self.steps - len(self.history)
        if self.history.maxlen == 0:
            raise Fault("reverse-watch requires a positive --history size")
        if first:
            raise Fault(f"no change to {name} since step {first}; seek {first} to inspect earlier history")
        raise Fault(f"no earlier change to {name}")

    def trace(self):
        return {"format": "chalkback/1", "source": self.source, "state": self.state(),
                "execution_digest": self.digest.hex()}


def unique_fields(pairs):
    fields = {}
    for name, value in pairs:
        if name in fields:
            raise Fault(f"duplicate trace field {name}")
        fields[name] = value
    return fields


def certificate_program(record):
    if not isinstance(record, dict) or record.get("format") != "chalkback/1":
        raise Fault("unknown trace format")
    source = record.get("source")
    state = record.get("state")
    if not isinstance(source, str) or not isinstance(state, dict):
        raise Fault("trace requires source and state")
    steps = state.get("steps")
    if type(steps) is not int or not 0 <= steps <= MAX_STEPS:
        raise Fault("invalid step count")
    return source, steps


def verify_final(vm, record):
    if compact(vm.trace()) != compact(record):
        raise Fault("replay mismatch in digest, schema, or state")



def replay(record):
    source, steps = certificate_program(record)
    vm = VM(source, history=0)
    for _ in range(steps):
        vm.step()
    verify_final(vm, record)
    return vm


def read_certificate(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_fields)


def verified_writes(record, name, changes_only):
    """Yield only committed writes, then validate the entire supplied certificate."""
    source, steps = certificate_program(record)
    vm = VM(source, history=0)
    for _ in range(steps):
        line, op, arg = vm.code[vm.pc]
        before = vm.env.get(name)
        changed = vm.step()
        if op == "store" and arg == name and (not changes_only or changed == name):
            yield {"step": vm.steps, "before_step": vm.steps - 1,
                   "source_line": line, "previous": before, "value": vm.env[name]}
    verify_final(vm, record)


def instruction_window(record, name, write, size):
    """Reconstruct only the end of the certified prefix leading to this witness."""
    target = write["step"] if write is not None else record["state"]["steps"]
    vm = VM(record["source"], history=0)
    recent = deque(maxlen=size)
    for _ in range(target):
        capture = vm.steps >= target - size
        if capture:
            line, op, arg = vm.code[vm.pc]
            frame = {"step": vm.steps + 1, "source_line": line, "op": op, "arg": arg,
                     "stack_depth_before": len(vm.stack), "stack_top_before": vm.stack[-3:],
                     "watched_before": vm.env.get(name)}
        vm.step()
        if capture:
            frame["watched_after"] = vm.env.get(name)
            recent.append(frame)
    return {"anchor": "write" if write is not None else "end-of-prefix",
            "through_step": target, "frames": list(recent)}


def compare_writes(left, right, name, changes_only=False, context=0):
    if not NAME.fullmatch(name):
        raise Fault("invalid variable name")
    if type(context) is not int or not 0 <= context <= 32:
        raise Fault("context size outside 0..32")
    reports = [verified_writes(record, name, changes_only) for record in (left, right)]
    totals = [0, 0]
    first = None
    for ordinal, pair in enumerate(zip_longest(*reports), 1):
        a, b = pair
        totals[0] += a is not None
        totals[1] += b is not None
        if first is None and (a is None or b is None or a["value"] != b["value"]):
            first = {"ordinal": ordinal, "left": a, "right": b}
    # Exhaust both streams even after the first discrepancy so both tails verify.
    result = {"variable": name, "mode": "changes" if changes_only else "all-stores",
              "left_count": totals[0], "right_count": totals[1], "first_difference": first,
              "left_digest": left["execution_digest"], "right_digest": right["execution_digest"]}
    if context and first is not None:
        result["context"] = {
            side: instruction_window(record, name, first[side], context)
            for side, record in (("left", left), ("right", right))
        }
    return result


class Debugger:
    def __init__(self, vm):
        self.vm = vm
        self.breaks, self.watches = set(), set()
        self.paused_break = False

    def locate(self, text):
        if text in self.vm.labels:
            pc = self.vm.labels[text]
            if pc < len(self.vm.code):
                return pc
        if text.isdecimal():
            for pc, (line, _, _) in enumerate(self.vm.code):
                if line == int(text):
                    return pc
        raise Fault("unknown label or non-executable line")

    def run(self, budget):
        vm = self.vm
        skip = self.paused_break
        self.paused_break = False
        for _ in range(budget):
            if vm.halted:
                return "halt"
            if vm.pc in self.breaks and not skip:
                self.paused_break = True
                return "break"
            skip = False
            changed = vm.step()
            if changed in self.watches:
                return "watch " + changed
        return "halt" if vm.halted else "budget"

    def command(self, words):
        op, args = words[0], words[1:]
        vm = self.vm
        if op in ("break", "clear") and len(args) == 1:
            pc = self.locate(args[0])
            if op == "break":
                self.breaks.add(pc)
            else:
                self.breaks.discard(pc)
        elif op in ("watch", "unwatch") and len(args) == 1 and NAME.fullmatch(args[0]):
            if op == "watch":
                self.watches.add(args[0])
            else:
                self.watches.discard(args[0])
        elif op == "step" and not args:
            vm.step()
            self.paused_break = False
        elif op == "back" and len(args) <= 1:
            vm.back(int(args[0]) if args else 1)
            self.paused_break = False
        elif op == "reverse-watch" and len(args) == 1 and NAME.fullmatch(args[0]):
            vm.reverse_watch(args[0])
            self.paused_break = False
        elif op == "seek" and len(args) == 1:
            target = int(args[0])
            if not 0 <= target <= vm.steps:
                raise Fault(f"seek outside recorded prefix 0..{vm.steps}")
            # Rebuild the undo window even when seeking to the current position.
            # An exhausted undo deque can then continue the search backwards.
            restored = VM(vm.source, vm.history.maxlen)
            for _ in range(target):
                restored.step()
            self.vm = restored
            self.paused_break = False
        elif op == "run" and len(args) <= 1:
            budget = int(args[0]) if args else 10000
            if not 1 <= budget <= MAX_STEPS:
                raise Fault("run budget outside 1..1000000")
            return self.run(budget)
        elif op == "state" and not args:
            return "state"
        else:
            raise Fault(f"unknown command or arguments: {' '.join(words)}")
        return op


def atomic_write(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False,
                                     mode="w", encoding="utf-8") as handle:
        temp = Path(handle.name)
    try:
        temp.write_text(data, encoding="utf-8")
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="action", required=True)
    run = subs.add_parser("debug", help="read commands from a script or standard input")
    run.add_argument("program", type=Path)
    run.add_argument("--script", type=Path)
    run.add_argument("--history", type=int, default=128)
    run.add_argument("--export", type=Path)
    check = subs.add_parser("replay", help="re-execute and verify a self-contained trace")
    check.add_argument("trace", type=Path)
    compare = subs.add_parser("compare", help="compare a variable's writes in two verified certificates")
    compare.add_argument("left", type=Path)
    compare.add_argument("right", type=Path)
    compare.add_argument("name")
    compare.add_argument("--context", type=int, default=0, metavar="N",
                         help="include the last N instructions at each witness (0..32)")
    compare.add_argument("--changes-only", action="store_true", help="ignore stores of the existing value")
    inspect = subs.add_parser("inspect", help="verify a certificate, then inspect an exact prefix state")
    inspect.add_argument("trace", type=Path)
    inspect.add_argument("step", type=int)
    args = parser.parse_args()
    try:
        if args.action == "replay":
            vm = replay(read_certificate(args.trace))
            print(compact({"verified_steps": vm.steps, "execution_digest": vm.digest.hex()}))
            return 0
        if args.action == "compare":
            result = compare_writes(read_certificate(args.left), read_certificate(args.right),
                                    args.name, args.changes_only, args.context)
            print(compact(result))
            return 0
        if args.action == "inspect":
            final = replay(read_certificate(args.trace))
            if not 0 <= args.step <= final.steps:
                raise Fault(f"inspect outside certified prefix 0..{final.steps}")
            prefix = VM(final.source, history=0)
            for _ in range(args.step):
                prefix.step()
            print(compact({"state": prefix.state(), "next_line": prefix.code[prefix.pc][0],
                           "prefix_digest": prefix.digest.hex()}))
            return 0
        if args.export and args.export.resolve() in {
                p.resolve() for p in (args.program, args.script) if p is not None}:
            raise Fault("trace destination collides with input")
        vm = VM(args.program.read_text(encoding="utf-8"), args.history)
        debugger = Debugger(vm)
        stream = args.script.open(encoding="utf-8") if args.script else sys.stdin
        interactive = stream is sys.stdin and stream.isatty()
        try:
            for line, raw in enumerate(stream, 1):
                words = raw.split("#", 1)[0].split()
                if not words:
                    continue
                if words == ["quit"]:
                    break
                try:
                    stop = debugger.command(words)
                except ValueError as exc:
                    if interactive:
                        print(f"command {line}: {exc}", file=sys.stderr)
                        continue
                    raise Fault(f"command {line}: {exc}") from exc
                vm = debugger.vm
                source_line, op, operand = vm.code[vm.pc]
                result = {"stop": stop, "line": source_line, "next": op, "arg": operand,
                          "steps": vm.steps, "reversible": len(vm.history)}
                if words[0] == "state":
                    result["state"] = vm.state()
                print(compact(result), flush=interactive)
        finally:
            if stream is not sys.stdin:
                stream.close()
        if args.export:
            atomic_write(args.export, compact(vm.trace()) + "\n")
        return 0
    except (ValueError, OSError, RecursionError) as exc:
        print(f"chalkback: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
