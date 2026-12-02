import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest
import tempfile

import meterwalk as mw

HERE = Path(__file__).parent


def run(*args):
    return subprocess.run([sys.executable, str(HERE / "meterwalk.py"), *map(str, args)],
                          capture_output=True, text=True)


class DeskTests(unittest.TestCase):
    def setUp(self):
        self.rows = mw.audit(mw.load_score(HERE / "fixtures/desk.musicxml"))

    def test_hand_cursor(self):
        row = self.rows[1]
        self.assertEqual([e["cursor_after"] for e in row["events"]], ["4/3", "4", "4", "1", "1", "2", "4"])
        self.assertEqual((row["events"][2]["start"], row["events"][2]["end"]), ("4/3", "7/3"))
        self.assertEqual(row["voices"], {"1": {"gaps": [], "occupied": "4"},
                                        "2": {"gaps": [["0", "1"]], "occupied": "3"}})

    def test_exact_lengths(self):
        self.assertEqual([r["nominal"] for r in self.rows], ["4","4","5/2","5/2",None])
        self.assertEqual([r["extent"] for r in self.rows], ["1","4","2","3","4"])
        self.assertEqual([[f["code"] for f in r["findings"]] for r in self.rows],
                         [["implicit-short"], ["voice-gap"], ["measure-short"], ["measure-over"], []])

    def test_fault_locations(self):
        bar = self.rows[3]
        location = bar["findings"][0]
        self.assertEqual((bar["measure"], location["q"], location["child"], location["voice"]), ("3","5/2",1,"1"))

    def test_exit_policy(self):
        score = HERE / "fixtures/desk.musicxml"
        self.assertEqual(run(score).returncode, 1)
        self.assertEqual(run(score,"--measure","1").returncode, 0)
        self.assertEqual(run(score,"--measure","unknown").returncode, 2)
        result = run(score, "--fail-on","never","--json")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout)["counts"]["error"], 2)

    def test_cursor_before_bar(self):
        broken = b"<score-partwise><part id='P'><measure number='x'><attributes><divisions>2</divisions></attributes><backup><duration>1</duration></backup></measure></part></score-partwise>"
        row, = mw.audit(mw.xml(broken))
        self.assertEqual((row["findings"][0]["code"],row["findings"][0]["q"]), ("backup-before-zero","-1/2"))

    def test_orphan_and_overlap(self):
        xml = b"""<score-partwise><part id="P"><measure number="x"><attributes><divisions>1</divisions></attributes>
        <note><chord/><duration>1</duration></note><note><rest/><duration>2</duration></note>
        <backup><duration>1</duration></backup><note><rest/><duration>2</duration></note>
        </measure></part></score-partwise>"""
        codes = [f["code"] for f in mw.audit(mw.xml(xml))[0]["findings"]]
        self.assertIn("orphan-chord", codes)
        self.assertIn("voice-overlap", codes)

    def test_explicit_missing_divisions(self):
        with self.assertRaisesRegex(mw.InputError, "P measure x.*missing divisions"):
            mw.audit(mw.xml(b'<score-partwise><part id="P"><measure number="x"><note><duration>1</duration></note></measure></part></score-partwise>'))

    def test_selected_part_ignores_other_instrument(self):
        xml = (HERE / "fixtures/desk.musicxml").read_text()
        extra = '<part id="P2"><measure number="1"><attributes><time number="1"><beats>3</beats><beat-type>4</beat-type></time></attributes></measure></part>'
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "two.musicxml"
            path.write_text(xml.replace("</score-partwise>", extra + "</score-partwise>"))
            result = run(path, "--part", "P1", "--measure", "3", "--json")
            self.assertEqual(result.returncode, 1)
            self.assertEqual(json.loads(result.stdout)["measures"][0]["part"], "P1")
            self.assertEqual(run(path, "--part", "P2").returncode, 2)

    def test_public_edition(self):
        score = HERE / "fixtures/volkslied.mxl"
        self.assertEqual(hashlib.sha256(score.read_bytes()).hexdigest(),
                         "f092304c0deee87556cd4d1c56635e931b41606fc6e38edb00a7815b75e1744c")
        rows = mw.audit(mw.load_score(score))
        self.assertEqual([r["extent"] for r in rows], (["1/2"] + ["3"]*7 + ["5/2"])*2)
        events = [e for row in rows for e in row["events"]]
        self.assertEqual(sum(e["kind"] == "backup" for e in events), 11)
        self.assertEqual(sum(e["kind"] == "chord" for e in events), 24)
        self.assertEqual(sum(f["level"] == "error" for r in rows for f in r["findings"]), 0)
        self.assertEqual(run(score,"--fail-on","review").returncode,1)


if __name__ == "__main__":
    unittest.main()
