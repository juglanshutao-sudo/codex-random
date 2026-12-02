import copy
import io
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

from bench import audit, cards, make_tape
from job import load, parse
from kerf import main
from replay import verify

DEMO = Path(__file__).parent / "demo"


class BenchTests(unittest.TestCase):
    def test_published_blanks_and_crosscuts(self):
        job = parse(load(DEMO / "nestbox.json"))
        tape = load(DEMO / "nestbox.tape.json")
        checked = audit(job, tape)
        self.assertEqual([s["origin"][1] for s in checked["steps"]], [0,353,606,859,1072,1275])
        self.assertEqual([s["b_size"][1] for s in checked["steps"]], [1147,894,641,428,225,102])
        self.assertTrue(all(s["axis"] == "H" for s in checked["steps"]))
        self.assertEqual(checked["area_mm2"], dict(stock=225000, parts=207000, kerf=2700,
                                                    offcuts=15300, unopened=0))
        html = cards(job, tape, checked)
        self.assertEqual(html.count("data-cut="), 6)
        self.assertIn("A 350 + 锯缝 3 + B 1147 = 1500 mm", html)
        self.assertIn("留给第 2 刀", html)
        self.assertIn("150 × 102 mm", html)

    def test_double_use_missing_ticket_rotation_and_wrong_size(self):
        job = parse(load(DEMO / "cabinet.json"))
        report = verify(job, load(DEMO / "cabinet.plan.json"))
        tape = make_tape(job, report)
        self.assertEqual(audit(job, tape)["area_mm2"], report["area_mm2"])
        html = cards(job, tape, audit(job, tape))
        self.assertIn("无需切割", html)
        self.assertIn("锯缝至边，无实体", html)
        self.assertIn("（转 90°）", html)
        for fault in ("consume_twice","too_early","missing","dimension","offset","grain","fingerprint"):
            with self.subTest(fault=fault):
                bad = copy.deepcopy(tape)
                ops = bad["operations"]
                if fault == "consume_twice": ops.append(ops[-1])
                if fault == "too_early": ops[0], ops[1] = ops[1], ops[0]
                if fault == "missing": ops.pop()
                if fault == "dimension": ops[0]["b_size"][1] += 1
                if fault == "offset": ops[0]["offset"] -= 1
                if fault == "grain": next(op for op in ops if op["op"] == "deliver")["rotated"] = True
                if fault == "fingerprint": bad["order_sha256"] = ""
                with self.assertRaises(ValueError):
                    audit(job, bad)

    def test_cli_rebuilds_saved_outputs_and_rejects_damaged_tape(self):
        order = str(DEMO / "nestbox.json")
        cert = str(DEMO / "nestbox.plan.json")
        with TemporaryDirectory() as work, redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            html, tape = (Path(work)/name for name in ("cards.html","tape.json"))
            self.assertEqual(main(["bench",order,cert,"-o",str(html)]),0)
            self.assertEqual(main(["bench",order,cert,"--format","json","-o",str(tape)]),0)
            self.assertEqual(html.read_bytes(),(DEMO/"nestbox.cards.html").read_bytes())
            self.assertEqual(tape.read_bytes(),(DEMO/"nestbox.tape.json").read_bytes())
            self.assertEqual(main(["audit",order,str(tape)]),0)
            tape.write_text(tape.read_text().replace('"offset": 350', '"offset": 349'))
            self.assertEqual(main(["audit",order,str(tape)]),2)
