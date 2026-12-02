import contextlib
import io
import json
import random
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET

from affine import concat, point
from interpreter import MAX_STEPS, ProgramError, compile_source, display, explain, verified_trace
from turtle_stack import main, render

ROOT = Path(__file__).resolve().parents[1]


def execute(body):
    return compile_source("canvas 90 80\n" + body)["events"]


class GeometryTests(unittest.TestCase):
    def test_noncommuting(self):
        def endpoint(ops):
            event = execute(ops + "\npath p none #000000 1\nM 3 4\nend")[-2]
            return event["segment"][1]
        self.assertEqual(endpoint("translate 5 6\nscale 2 3"), [11, 18])
        self.assertEqual(endpoint("scale 2 3\ntranslate 5 6"), [16, 30])

    def test_product_against_sequential_point(self):
        rng = random.Random(841)
        for _ in range(450):
            left, right = [[rng.randint(-12,12) for _ in range(6)] for _ in range(2)]
            xy = [rng.randint(-50,50) for _ in range(2)]
            self.assertEqual(point(concat(left, right), *xy), point(left, *point(right, *xy)))

    def test_curves_and_close(self):
        events = execute("matrix -1 1 2 0 7 -2\npath p #abcdef none 0\nM 0 0\n"
                         "Q 2 4 3 -3\nC 1 2 3 4 5 6\nZ\nend")
        self.assertEqual(display(events)["paths"][0]["segments"],
                         [["M", [7, -2]], ["Q",[13,0],[-2,1]],
                          ["C",[10,-1],[12,1],[14,3]],["Z"]])

    def test_scope_origin_and_callsite(self):
        events = execute("def inner\npush\nrotate 90\nL 3 4\npop\ndone\n"
                         "def outer\nscale 2 3\nuse inner\nL 1 2\ndone\n"
                         "translate 20 30\npath a #000000 none 0\nM 0 0\nuse outer\nL 7 5\nend")
        first, middle, last = [e for e in events if e["op"] == "L"]
        self.assertEqual(first["segment"][1], [12,39])
        self.assertEqual(first["calls"], [16,10])
        self.assertEqual(middle["segment"][1], [22,36])
        self.assertEqual(last["segment"][1], [27,35])
        self.assertEqual([e["op"] for e in explain(events,first["step"])["transforms"]],
                         ["translate","scale","rotate"])
        self.assertEqual([e["op"] for e in explain(events,last["step"])["transforms"]], ["translate"])

    def test_midpath_restore_does_not_move_old_points(self):
        events = execute("path p none #000000 1\nM 4 6\npush\nscale 0 -1\nL 4 6\n"
                         "pop\nL 7 8\nZ\nend")
        self.assertEqual(display(events)["paths"][0]["segments"],
                         [["M",[4,6]],["L",[0,-6]],["L",[7,8]],["Z"]])

    def test_trace_and_prefix(self):
        doc = compile_source((ROOT/"examples/iris.tstk").read_text())
        other = verified_trace(render(doc, "trace"))
        self.assertEqual(render(other,"svg")+"\n",(ROOT/"examples/iris.svg").read_text())
        partial = ET.fromstring(render(other,"svg",4))
        self.assertEqual(partial[0].attrib["d"],"M 0 0 L 320 0")
        self.assertEqual(len(display(other["events"])["paths"]),14)
        self.assertEqual(max(len(e["calls"]) for e in other["events"]),3)
        doc["events"][3]["segment"][1][0] += 1
        with self.assertRaisesRegex(ProgramError, "differs"):
            verified_trace(json.dumps(doc))

    def test_parser_and_state_diagnostics(self):
        for body, message in [
            ("pop","matching push"), ("push","matching pop"), ("use gone","unknown symbol"),
            ("def A\nuse A\ndone\nuse A","recursive"), ("def A\npop\ndone\npush\nuse A\npop","in this scope"),
            ("M 0 0","open path"), ("path p none none 0\nL 1 1","starting with M"),
            ("path p none none 0\nM 1 1","matching end"), ("path p none none 0\nend","empty path"),
            ("matrix 1 2 3","expects 6"), ("scale 1e12 1e12\nscale 2 2","finite"),
            ("rotate nan","decimal"), ("translate 1e999 0","finite"),
            ("path p red none 1","rrggbb"), ("def A","missing done")]:
            with self.subTest(body=body), self.assertRaisesRegex(ProgramError, message):
                execute(body)

    def test_expansion_limit(self):
        src = ["def a0", "rotate 1", "done"]
        for i in range(1,15):
            src.extend([f"def a{i}", f"use a{i-1}", f"use a{i-1}", "done"])
        with self.assertRaisesRegex(ProgramError,str(MAX_STEPS)):
            execute("\n".join(src+["use a14"]))

    def test_cli_atomic_errors_and_self_target(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp)/"invalid.tstk"
            target = Path(tmp)/"work.svg"
            source.write_text("canvas 10 10\npop")
            target.write_text("original")
            with contextlib.redirect_stderr(io.StringIO()) as err:
                self.assertEqual(main(["run",str(source),"-o",str(target)]),2)
                self.assertIn("line 2",err.getvalue())
                self.assertEqual(target.read_text(),"original")
                source.write_text("canvas 10 10")
                self.assertEqual(main(["run",str(source),"-o",str(source)]),2)
                self.assertEqual(source.read_text(),"canvas 10 10")
