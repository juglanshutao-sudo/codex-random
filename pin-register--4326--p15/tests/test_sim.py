import csv
from io import StringIO
import itertools
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from circuit import CircuitError, compile_net, validate_frames

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples"


def run(*args):
    return subprocess.run([sys.executable, "-B", ROOT / "beat.py", *args],
                          capture_output=True, text=True)


class Simulation(unittest.TestCase):
    def test_ring_all_declaration_orders(self):
        original = [s for s in (EX / "ring.net").read_text().splitlines() if s.startswith("reg")]
        for lines in itertools.permutations(original):
            net = compile_net("\n".join(lines))
            states = ["".join(str(row[n]) for n in "abc")
                      for _, phase, _, row in net.phases([{}] * 4) if phase == "after"]
            self.assertEqual(states, ["010", "001", "100", "010"])

    def test_decade_against_arithmetic(self):
        net = compile_net((EX / "decade.net").read_text())
        for values in itertools.product((0, 1), repeat=5):
            flags = [0] * 12 + list(values)
            counter = 0
            for tick, phase, _, frame in net.phases([{"reset": v} for v in flags]):
                if phase == "after":
                    counter = 0 if flags[tick-1] else (counter + 1) % 10
                measured = sum(frame[f"q{i}"] << i for i in range(4))
                self.assertEqual(measured, counter)

    def test_cycle_path_excludes_downstream(self):
        with self.assertRaisesRegex(CircuitError, "combinational cycle") as caught:
            compile_net((EX / "cycle.net").read_text())
        self.assertNotIn("tail", str(caught.exception))
        for n in "xyz":
            self.assertIn(n + "(line ", str(caught.exception))
        with self.assertRaisesRegex(CircuitError, "a.* -> a"):
            compile_net("gate a not a")

    def test_diagnostics(self):
        for text in ["", "input e\nreg e 1 0", "gate n not absent", "reg q 2 q",
                     "reg q 0 typo", "gate x foo 0", "gate x or 0", "input clk", "input #"]:
            with self.subTest(text=text), self.assertRaises(CircuitError):
                compile_net(text)
        for frames in [[], [{}], [{"r":True}], [{"r":1.0}], [{"r":2}],
                       [{"r":0,"extra":0}], {"r":1}]:
            with self.subTest(frames=frames), self.assertRaises(CircuitError):
                validate_frames(frames, ["r"])

    def test_no_register_logic(self):
        net = compile_net("input a\ngate copy buf a\ngate out mux a 1 0")
        traces = list(net.phases([{"a": 0}, {"a": 1}]))
        self.assertEqual([r["out"] for _, _, _, r in traces], [1, 1, 0, 0])

    def test_command_and_invalid_output_preservation(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "wave.vcd"
            p = run(EX/"ring.net", EX/"ring.json", "--vcd", out)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertEqual(p.stdout, (ROOT/"evidence/ring.csv").read_text())
            self.assertEqual(out.read_bytes(), (ROOT/"evidence/ring.vcd").read_bytes())
            broken = Path(directory) / "stim.json"
            broken.write_text('[{"reset":1,"reset":0}]')
            p = run(EX/"decade.net", broken, "--vcd", out)
            self.assertEqual((p.returncode, p.stdout), (2,""))
            self.assertIn("duplicate", p.stderr)
            self.assertEqual(out.read_bytes(), (ROOT/"evidence/ring.vcd").read_bytes())
            p = run(EX/"ring.net", broken, "--vcd", broken)
            self.assertEqual(p.returncode, 2)
            self.assertIn("must differ", p.stderr)


if __name__ == "__main__":
    unittest.main()
