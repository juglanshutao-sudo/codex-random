"""Run from the project directory: python -B -m unittest -v"""
import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import courier
import counter
import machine


SOURCE = "examples/transfer.ctr"
TABLE = "examples/transfer.frac"


def invoke(*argv):
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        status = courier.main(argv)
    return status, [json.loads(row) for row in output.getvalue().splitlines()]


class Integration(unittest.TestCase):
    def test_transfer_grid(self):
        for a in range(5):
            for b in range(5):
                with self.subTest(a=a, b=b):
                    status, events = invoke("compare", SOURCE, TABLE, "--a", str(a), "--b", str(b))
                    self.assertEqual(status, 0)
                    boundaries = [e for e in events if e["event"] == "boundary"]
                    expected = [("take", a, b)]
                    for i in range(a):
                        expected.extend([("give", a-i-1, b+i), ("take", a-i-1, b+i+1)])
                    expected.append(("done", 0, a+b))
                    self.assertEqual([(e["pc"], e["A"], e["B"]) for e in boundaries], expected)
                    status, raw = invoke("raw", TABLE, str(5 * 2**a * 3**b))
                    self.assertEqual(status, 0)
                    self.assertEqual([e["integer"] for e in boundaries],
                                     [raw[0]["integer"]] + [e["after"] for e in raw[2:-1:2]])
                    self.assertEqual(raw[-1]["integer"], 11 * 3**(a+b))

    def test_external_raw_addition(self):
        # Wolfram Function Repository's Fractran Basic Example #1.
        with tempfile.TemporaryDirectory() as d:
            p = Path(d, "add.frac")
            p.write_text("6/4\n")
            code, rows = invoke("raw", str(p), str(2**4 * 3**7))
            self.assertEqual((code, rows[-1]["integer"], rows[-1]["micro"]), (0, 3**11, 4))

    def test_serialized_build(self):
        result = subprocess.check_output([sys.executable, "-B", "courier.py", "compile", SOURCE], text=True)
        self.assertEqual(result, Path(TABLE).read_text())

    def test_mutation(self):
        code, events = invoke("compare", SOURCE, "examples/swapped.frac")
        last = events[-1]
        self.assertEqual((code, last["expected"]["line"], last["observed"], last["micro"]),
                         (1, 3, ["done", 3, 1], 2))

    def test_unexecuted_rule_at_source_halt(self):
        status, events = invoke("compare", "examples/halt.ctr", "examples/extra.frac",
                                "--a", "0", "--b", "0", "--micro", "0")
        self.assertEqual(status, 1)
        self.assertEqual([e["event"] for e in events], ["boundary", "mismatch"])
        self.assertEqual(events[-1]["pending"], {"rule": 3, "before": 5, "after": 1, "executed": False})
        self.assertEqual(events[-1]["last_boundary"]["micro"], 0)

    def test_limits(self):
        for option, num, cause, n in [("--steps","1","source_steps",84),
                                       ("--micro","1","micro_steps",156),
                                       ("--bits","7","integer_bits",120)]:
            code, events = invoke("compare", SOURCE, TABLE, option, num)
            self.assertEqual((code, events[-1]["cause"], events[-1]["integer"]), (3, cause, n))
            self.assertEqual(events[-1]["last_boundary"]["integer"], 84 if option == "--steps" else 120)
        code, events = invoke("compare", SOURCE, TABLE, "--steps","7", "--micro","14")
        self.assertEqual((code, events[-1]["event"]), (0,"halt"))

    def test_self_loop_replay(self):
        args = ("compare", "examples/self.ctr", "examples/self.frac", "--a","0", "--b","1", "--micro","3")
        code, events = invoke(*args)
        self.assertEqual((code, events[-1]["last_boundary"]["integer"], events[-1]["integer"]), (3,5,7))
        self.assertEqual(invoke(*args), (code,events))

    def test_halt_with_empty_table_and_inc_self(self):
        with tempfile.TemporaryDirectory() as d:
            src, frac = Path(d, "test.ctr"), Path(d, "test.frac")
            src.write_text("h: HALT")
            frac.write_text("")
            self.assertEqual(invoke("compare", str(src), str(frac), "--micro", "0")[0], 0)
            src.write_text("loop: INC A loop")
            code = counter.parse(src.read_text())
            frac.write_text(counter.compile_text(code,counter.symbols(code)))
            _, events = invoke("compare", str(src), str(frac), "--steps", "4")
            self.assertEqual(events[-1]["last_boundary"]["A"], 7)

    def test_rejects_invalid_inputs(self):
        for src in ["", "x: HALT\nx: HALT", "x: INC Z x", "x: DEC A x missing", "x: INC A"]:
            with self.assertRaises(ValueError):
                counter.parse(src)
        for table in ["1/0", "-2/5", "0/5", "2 / 3"]:
            with self.assertRaises(ValueError):
                machine.load(table)


if __name__ == "__main__":
    unittest.main()
