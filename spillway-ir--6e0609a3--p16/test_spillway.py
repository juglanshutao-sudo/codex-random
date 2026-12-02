from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from alloc import build
from ir import interpret, parse
from machine import execute, pressure
from verify import verify

ROOT = Path(__file__).resolve().parent
PRESSURE = (ROOT / "examples/pressure.ssa").read_text()


class SpillwayTests(unittest.TestCase):
    def test_double_spill_full_budget(self):
        artifact = build(PRESSURE, 3)
        block = verify(artifact)
        image = artifact["target"]
        self.assertEqual(image["code"][6:10],
                         [["LD", 1, 0], ["LD", 2, 1], ["SUB", 8, 1, 1, 2], ["ST", 2, 1]])
        self.assertEqual(pressure(image)["peak_registers"], 3)
        result, events = execute(image, [101, -41, 23], True)
        self.assertEqual([event["reg"][0] for event in events[5:11]], [46]*6)
        self.assertEqual(result, 54)
        self.assertEqual(result, interpret(block, [101, -41, 23]))
        self.assertEqual(artifact, build(PRESSURE, 3))

    def test_reuse_pins_right_input_during_left_reload(self):
        base = build(PRESSURE, 3)
        optimized = build(PRESSURE, 3, reuse_reloads=True)
        self.assertEqual(base["homes"], optimized["homes"])
        self.assertEqual(optimized, build(PRESSURE, 3, reuse_reloads=True))
        block = verify(optimized)
        image = optimized["target"]
        # %a must be reloaded. %b survives in r2 across the load and the
        # subtraction result which formerly occupied r1 is dead.
        self.assertEqual(image["code"][9:12],
                         [["LD", 1, 0], ["XOR", 8, 1, 1, 2], ["ST", 0, 1]])
        stats = pressure(image)
        self.assertEqual((stats["loads"], stats["stores"], stats["peak_registers"]), (1, 4, 3))
        for v in ([101, -41, 23], [0, 0, 0], [-99999, 1024, 127]):
            self.assertEqual(execute(image, v)[0], interpret(block, v))

    def test_equal_cost_when_no_spills(self):
        text = (ROOT/"examples/clear.ssa").read_text()
        self.assertEqual(build(text, 4), build(text, 4, reuse_reloads=True))

    def test_no_spill_and_reused_register(self):
        bundle = build((ROOT/"examples/clear.ssa").read_text(), 4)
        verify(bundle)
        self.assertEqual(bundle["target"]["slots"], 0)
        self.assertEqual(bundle["target"]["code"][2], ["MUL", 16, 0, 0, 1])
        self.assertEqual(execute(bundle["target"], [-32768])[0], 0)

    def test_slot_reuse_and_unused_definition(self):
        p = build("%x:i8 = const 1\n%dead:i8 = const 2\n%y:i8 = add %x, %x\nret i8 %y", 2)
        verify(p)
        self.assertEqual(p["homes"]["%dead"][:2], [3, 4])
        self.assertEqual(p["homes"]["%x"][2:], p["homes"]["%y"][2:])
        self.assertEqual(sum(row[0]=="LD" for row in p["target"]["code"]), 2)

    def test_arithmetic_vectors(self):
        for w in (8, 16, 32, 64):
            hi = 2**(w-1)-1
            for op, a, b, expected in [("add", hi, 1, -hi-1), ("sub", -hi-1, 1, hi),
                                        ("mul", hi, 2, -2), ("xor", -7, 3, -6),
                                        ("or", -7, 3, -5), ("and", -7, 3, 1)]:
                with self.subTest(w=w, op=op):
                    p = build(f"%a:i{w} = arg 0\n%b:i{w} = arg 1\n%c:i{w} = {op} %a, %b\nret i{w} %c", 2)
                    self.assertEqual(interpret(verify(p), [a,b]), expected)
                    self.assertEqual(execute(p["target"], [a,b])[0], expected)

    def test_bad_ir(self):
        for file, match in [("bad-type","expected i8"), ("use-before-def","use before")]:
            with self.assertRaisesRegex(ValueError, match):
                parse((ROOT/f"examples/{file}.ssa").read_text())
        for text in ["%a:i8 = arg 0", "%a:i8 = const 1\n%a:i8 = const 2\nret i8 %a",
                     "%a:i8 = arg 1\nret i8 %a", "%a:i7 = const 1\nret i8 %a"]:
            with self.assertRaises(ValueError):
                parse(text)
        for k in (1, 33, True):
            with self.assertRaises(ValueError):
                build(PRESSURE, k)

    def test_independent_isa_failures(self):
        for row, msg in [(["LD", 0, 0], "uninitialized s0"), (["LD", 2, 0], "out of range"),
                         (["ST", 0, 0], "uninitialized r0"), (["RET", 8, 0], "terminal RET")]:
            image = {"registers": 2, "slots": 1, "code": [row, ["RET", 8, 0]]}
            with self.assertRaisesRegex(ValueError, msg):
                execute(image, [])
        with self.assertRaisesRegex(ValueError, "integer arguments"):
            execute(build(PRESSURE, 3)["target"], [1, 2])

    def test_symbolic_kills_alias_that_zero_inputs_hide(self):
        p = build(PRESSURE, 3)
        p["target"]["code"][8][4] = 1
        self.assertEqual(execute(p["target"], [0,0,0])[0], 0)
        with self.assertRaisesRegex(ValueError, "pc 8.*expected operands"):
            verify(p)

    def test_reviewed_live_home_forgery(self):
        bundle = json.loads((ROOT/"evidence/review/corrupt16.json").read_text())
        numeric, trace = execute(bundle["target"], [5, 9], True)
        self.assertEqual(numeric, 14)
        self.assertEqual(trace[4]["reg"][:2], [9, 9])
        with self.assertRaisesRegex(ValueError, "pc 4.*%a.*reg0.*%b"):
            verify(bundle)
        # Temporary displacement restored before the same boundary is legal.
        bundle["groups"] = [1, 5, 1, 1]
        verify(bundle)

    def test_stack_home_forgery(self):
        bundle = build("%a:i8 = arg 0\n%b:i8 = arg 1\n%c:i8 = add %a, %b\nret i8 %c", 2)
        bundle["target"]["code"].insert(4, ["ST", 0, 0])
        bundle["groups"][1] += 1
        with self.assertRaisesRegex(ValueError, "pc 4.*%a.*slot0.*%b"):
            verify(bundle)

    def test_home_interval_and_group_mutations(self):
        original = build(PRESSURE, 3)
        for name, fn in [
            ("overlaps", lambda p: p["homes"]["%a"].__setitem__(3, 1)),
            ("wrong interval", lambda p: p["homes"]["%a"].__setitem__(1, 1)),
            ("permanent home", lambda p: p["homes"]["%k"].__setitem__(3, 2)),
            ("cover code", lambda p: p["groups"].__setitem__(0, 100))]:
            p = deepcopy(original)
            fn(p)
            with self.assertRaisesRegex(ValueError, name):
                verify(p)

    def test_cli_saved_roundtrip_and_errors(self):
        def cmd(*args):
            return subprocess.run([sys.executable, "-B", str(ROOT/"spillway.py"), *map(str,args)],
                                  capture_output=True, text=True)
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)/"demo.json"
            self.assertEqual(cmd("compile", ROOT/"examples/pressure.ssa", "-o", dest).returncode, 0)
            replay = cmd("run", dest, "--args", 101, -41, 23, "--trace")
            self.assertEqual(replay.returncode, 0)
            self.assertIn("SSA 54   TARGET 54", replay.stdout)
            optimized = Path(tmp)/"optimized.json"
            self.assertEqual(cmd("compile", ROOT/"examples/pressure.ssa", "--reuse-reloads",
                                 "-o", optimized).returncode, 0)
            self.assertIn("LD=1  ST=4", cmd("run", optimized, "--args", 101,-41,23).stdout)
            before = dest.read_bytes()
            self.assertEqual(cmd("compile", ROOT/"examples/bad-type.ssa", "-o", dest).returncode, 2)
            self.assertEqual(dest.read_bytes(), before)
            p = json.loads(before)
            p["target"]["code"][8][4] = 1
            dest.write_text(json.dumps(p))
            broken = cmd("run", dest, "--args", 0, 0, 0)
            self.assertEqual(broken.returncode, 2)
            self.assertIn("pc 8", broken.stderr)


if __name__ == "__main__":
    unittest.main()
