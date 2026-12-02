"""Forward-only reference works on source tokens, away from the VM bytecode/journal."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

HERE = Path(__file__).resolve().parent


def reference(source, tape, limit=512):
    lines = []
    labels = {}
    for line in source.splitlines():
        line = line.split("#")[0].strip()
        if ":" in line:
            label, line = line.split(":")
            labels[label] = len(lines)
        if line.split():
            lines.append(line.split())
    pc, cursor = 0, 0
    stack, output, memory = [], [], {}
    states = []
    halted = False
    while True:
        states.append(dict(pc=pc, cursor=cursor, stack=stack.copy(), output=output.copy(),
                           memory=memory.copy(), halted=halted))
        if halted:
            return states, None
        if len(states) > limit:
            raise AssertionError("invalid fixture: exceeded reference budget")
        if pc == len(lines):
            return states, "end of program"
        op, *args = lines[pc]
        # The last snapshot captures the state before a possibly faulting instruction.
        try:
            if op == "PUSH":
                stack.append(int(args[0]))
            elif op == "DUP":
                stack.append(stack[-1])
            elif op == "DROP":
                stack.pop()
            elif op == "SWAP":
                stack[-2], stack[-1] = stack[-1], stack[-2]
            elif op in ("ADD", "SUB", "MUL", "DIV"):
                b, a = stack.pop(), stack.pop()
                if op == "DIV" and b == 0:
                    return states, "division by zero"
                if op == "ADD":
                    c = a + b
                elif op == "SUB":
                    c = a - b
                elif op == "MUL":
                    c = a * b
                else:
                    c = int(a / b)  # int32 operands, truncation toward zero
                if not -(2**31) <= c < 2**31:
                    return states, "integer overflow"
                stack.append(c)
            elif op == "READ":
                if cursor == len(tape):
                    return states, "input exhausted"
                stack.append(tape[cursor])
                cursor += 1
            elif op == "EMIT":
                output.append(stack.pop())
            elif op == "STORE":
                memory[args[0]] = stack.pop()
            elif op == "LOAD":
                if args[0] not in memory:
                    return states, "uninitialized cell"
                stack.append(memory[args[0]])
            elif op == "JMP" or (op == "JZ" and stack.pop() == 0):
                pc = labels[args[0]]
                continue
            elif op == "HALT":
                halted = True
            pc += 1
        except IndexError:
            return states, "stack underflow"


class PrefixTests(unittest.TestCase):
    def check_prefixes(self, source, tape=()):
        from unspool import Machine, assemble, Fault
        expected, reason = reference(source, tape)
        vm = Machine(assemble(source), tape)
        for index, state in enumerate(expected):
            self.assertEqual(vm.state(), state, index)
            if index + 1 < len(expected):
                vm.step()
        size = len(expected) - 1
        if reason:
            for _ in range(2):
                with self.assertRaisesRegex(Fault, reason):
                    vm.step()
                self.assertEqual(vm.state(), expected[-1])
                self.assertEqual((vm.position, len(vm.history)), (size, size))
        for index in reversed(range(size)):
            vm.back()
            self.assertEqual(vm.state(), expected[index], index)
        for index in range(1, size + 1):
            vm.replay()
            self.assertEqual(vm.state(), expected[index], index)
        return expected[-1]

    def test_examples(self):
        for name, tape in [("countdown", (3,)), ("countdown", (0,)),
                           ("register", (20, -7)), ("divide", (-4,)), ("divide", (0,))]:
            with self.subTest(name=name, tape=tape):
                self.check_prefixes((HERE / f"examples/{name}.us").read_text(), tape)

    def test_stack_arithmetic_and_absence(self):
        self.check_prefixes("PUSH -7\nPUSH 2\nDIV\nPUSH 5\nSWAP\nDUP\nMUL\nADD\nEMIT\n"
                            "PUSH 0\nSTORE x\nPUSH 7\nSTORE x\nLOAD x\nDROP\nHALT")

    def test_fault_prefixes(self):
        for src in ["", "READ", "LOAD missing", "PUSH 1", "PUSH 2147483647\nPUSH 1\nADD",
                    "PUSH -2147483648\nPUSH -1\nDIV", "PUSH 2\nPUSH 0\nDIV",
                    "PUSH 1\nPUSH 2\nMUL\nADD", "PUSH 1\nSWAP", "EMIT", "JZ end\nend: HALT",
                    "STORE fresh", "DUP", "DROP"]:
            with self.subTest(src=src):
                self.check_prefixes(src)

    def test_assembler_diagnostics(self):
        from unspool import AssemblyError, assemble
        for src in ["a: HALT\na: HALT", "JMP unknown", "LOAD", "JMP end\nend:",
                    "PUSH 2147483648", "PUSH 1 2", "PUSH !", "BAD", "LOAD 7"]:
            with self.subTest(src=src), self.assertRaisesRegex(AssemblyError, r"line \d+"):
                assemble(src)

    def test_cli_tutorial_and_failure(self):
        def cli(*args):
            return subprocess.run([sys.executable, "-B", "unspool.py", *args], cwd=HERE,
                                  capture_output=True, text=True)
        lesson = cli("examples/countdown.us", "--input", "3", "--script", "examples/countdown.session")
        self.assertEqual(lesson.returncode, 0, lesson.stderr)
        events = [json.loads(line) for line in lesson.stdout.splitlines()]
        self.assertEqual([events[i]["state"]["output"] for i in (1, 2, 3)], [[3], [], [3]])
        self.assertEqual(events[-1]["state"]["output"], [3, 2, 1])
        failed = cli("examples/divide.us", "--input", "0", "--run")
        self.assertNotEqual(failed.returncode, 0)
        self.assertIn("division by zero", failed.stderr)
        self.assertEqual(json.loads(failed.stdout)["state"]["stack"], [18, 0])


if __name__ == "__main__":
    unittest.main()
