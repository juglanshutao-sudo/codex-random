from pathlib import Path
import unittest

from assembler import assemble, SourceError
from machine import decode, execute, BytecodeError, MachineError

HERE = Path(__file__).resolve().parent


class AssemblerTests(unittest.TestCase):
    def test_cascade(self):
        image = assemble((HERE / "examples/cascade.jf").read_text())
        self.assertEqual([r.promoted for r in image.rounds], [[3], [2], []])
        self.assertEqual([r.symbols["near"] for r in image.rounds], [129, 130, 131])
        self.assertEqual(image.code[:6], bytes.fromhex("31 80 00 31 00 01"))
        self.assertEqual(image.symbols, {"entry": 0, "near": 131, "far": 262})

    def test_short_edges(self):
        for n, expected in [(127, "30 7f"), (128, "31 80 00")]:
            self.assertTrue(assemble(f"jmp t\n.pad {n}\nt: halt").code.startswith(bytes.fromhex(expected)))
        for n, expected in [(126, "30 80"), (127, "31 7e ff")]:
            self.assertTrue(assemble(f"t: .pad {n}\njmp t").code.endswith(bytes.fromhex(expected)))

    def test_long_edges(self):
        self.assertEqual(assemble("jmp t\n.pad 32767\nt: halt").code[:3], b"\x31\xff\x7f")
        self.assertEqual(assemble("t: .pad 32765\njmp t").code[-3:], b"\x31\x00\x80")
        for source in ["jmp t\n.pad 32768\nt: halt", "t: .pad 32766\njmp t"]:
            with self.assertRaisesRegex(SourceError, "16-bit"):
                assemble(source)

    def test_errors(self):
        for source in ["", "jmp nowhere", "t: nop\nt: nop", "jmp t\nt:", "x: .pad 0",
                       "out 1", "set 128", "set -129", "foo", "jmp 0", "1bad: nop", "set x"]:
            with self.subTest(source=source), self.assertRaises(SourceError):
                assemble(source)

    def test_countdown(self):
        src = (HERE / "examples/countdown.jf").read_text()
        for wide in [False, True]:
            image = assemble(src, all_long=wide)
            result = execute(image.code)
            self.assertEqual((result.output, result.acc), ([4, 3, 2, 1], 0))
            self.assertEqual(result.trace[-1].name, "halt")
        self.assertLess(len(assemble(src).code), len(assemble(src, all_long=True).code))


class MachineTests(unittest.TestCase):
    def test_hand_encoded(self):
        # set -1, jz falls through, add 1, jnz falls through, out, halt
        data = bytes.fromhex("10 ff 32 05 11 01 34 f8 20 ff")
        result = execute(data)
        self.assertEqual(result.output, [0])
        self.assertEqual([s.pc for s in result.trace], [0, 2, 4, 6, 8, 9])
        self.assertEqual(decode(data)[3].target, 0)

    def test_invalid_binary(self):
        for data in [b"", b"\x7f", b"\x31\x00", b"\x30\xff\xff",
                     b"\x30\x00", b"\x30\x80", b"\xff\x80"]:
            with self.subTest(data=data), self.assertRaises(BytecodeError):
                decode(data)

    def test_vm_faults(self):
        with self.assertRaisesRegex(MachineError, "step limit"):
            execute(b"\x30\xfe", limit=12)
        with self.assertRaisesRegex(MachineError, "fell off"):
            execute(b"\x00")


class CommandTests(unittest.TestCase):
    def test_full_workflow(self):
        import json
        import subprocess
        import sys
        import tempfile

        def call(*args):
            return subprocess.run([sys.executable, "-B", str(HERE / "foundry.py"), *args],
                                  check=True, capture_output=True, text=True).stdout

        with tempfile.TemporaryDirectory() as tmp:
            image = Path(tmp) / "count.jfb"
            src = HERE / "examples/countdown.jf"
            call("asm", src, "-o", image)
            self.assertIn("-5", call("dis", image))
            self.assertEqual(json.loads(call("run", image, "--trace"))["output"], [4, 3, 2, 1])
            report = json.loads(call("explain", src, "--json"))
            self.assertEqual(report["rounds"][-1]["symbols"], {"loop": 2, "end": 11})


class LimitTests(unittest.TestCase):
    def test_last_step_falls_off(self):
        with self.assertRaisesRegex(MachineError, "fell off"):
            execute(b"\x00", limit=1)

    def test_exact_instruction_budget(self):
        self.assertEqual(execute(b"\xff", limit=1).steps, 1)
        with self.assertRaisesRegex(MachineError, "positive"):
            execute(b"\xff", limit=0)

    def test_image_limit(self):
        self.assertEqual(len(assemble(".pad 65535\nhalt").code), 65536)
        with self.assertRaisesRegex(SourceError, "65536"):
            assemble(".pad 65535\nnop\nhalt")

    def test_failed_assembly_preserves_destination(self):
        import subprocess
        import sys
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "bad.jf"
            output = Path(tmp) / "old.jfb"
            source.write_text("jmp missing")
            output.write_bytes(b"prior")
            result = subprocess.run([sys.executable, "-B", str(HERE / "foundry.py"),
                                     "asm", source, "-o", output], capture_output=True)
            self.assertEqual(result.returncode, 1)
            self.assertIn(b"line 1", result.stderr)
            self.assertEqual(output.read_bytes(), b"prior")
