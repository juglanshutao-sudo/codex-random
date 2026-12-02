import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

from score_cues import analyze, encode, read_score, xml

BASE = Path(__file__).resolve().parent
DEMO = BASE / "examples/duo.musicxml"


def run(*argv):
    return subprocess.run([sys.executable, "-B", str(BASE / "score_cues.py"), *map(str, argv)],
                          capture_output=True, text=True, check=False)


class Entrances(unittest.TestCase):
    def test_hand_counted_sections(self):
        rows = analyze(read_score(DEMO))
        self.assertEqual([(r["section"], r["mark_measure"], r["mark_q"], r["part_id"],
                           r["entry_measure"], r["entry_q"], r["silent_bars"]) for r in rows],
                         [(1, "0", "0", "Fl", "0", "0", 0), (1, "0", "0", "Vc", "0", "0", 0),
                          (2, "1", "1", "Fl", "1", "4/3", 0), (2, "1", "1", "Vc", "2", "1", 0),
                          (3, "3a", "0", "Fl", None, None, 1), (3, "3a", "0", "Vc", None, None, 1)])
        self.assertEqual([r["mark"] for r in rows[::2]], ["起始", "A", "A"])

    def test_filter_does_not_discard_other_part_marks(self):
        rows = analyze(read_score(DEMO), ["Vc"])
        self.assertEqual([(r["mark"], r["status"]) for r in rows],
                         [("起始", "entry"), ("A", "entry"), ("A", "no_new_attack")])

    def test_barline_and_non_attacks(self):
        root = xml("""<score-partwise><part-list><score-part id="d">
          <part-name>Gong</part-name></score-part></part-list><part id="d">
          <measure number="a"><attributes><divisions>2</divisions></attributes>
          <forward><duration>6</duration></forward>
          <direction><direction-type><rehearsal>K</rehearsal></direction-type></direction>
          </measure><measure number="b">
          <note><rest/><duration>1</duration></note>
          <note><grace/><unpitched/></note><note><unpitched/><duration>3</duration></note>
          </measure></part></score-partwise>""")
        rows = analyze(root)
        self.assertEqual((rows[0]["status"], rows[0]["silent_bars"]), ("no_new_attack", 1))
        self.assertEqual((rows[1]["mark_measure"], rows[1]["mark_q"], rows[1]["entry_q"]), ("b", "0", "1/2"))

    def test_tie_only_bar_not_counted_as_silent(self):
        root = read_score(DEMO)
        root.find("part[@id='Fl']/measure[@number='1']/direction/offset").text = "-18"
        rows = analyze(root, ["Vc"])
        self.assertEqual((rows[1]["mark_q"], rows[1]["silent_bars"]), ("0", 0))

    def test_compressed_and_cli_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            mxl, out = Path(tmp)/"orchestra.mxl", Path(tmp)/"entrances.json"
            with zipfile.ZipFile(mxl, "w", zipfile.ZIP_DEFLATED) as z:
                z.writestr("META-INF/container.xml", '<container><rootfiles><rootfile full-path="s/duo.xml"/></rootfiles></container>')
                z.write(DEMO, "s/duo.xml")
            proc = run(mxl, "--format", "json", "--part", "Fl", "-o", out)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            rows = json.loads(out.read_text())
            self.assertEqual([r["entry_q"] for r in rows], ["0", "4/3", None])
            self.assertEqual(list(csv.DictReader(io.StringIO(encode(rows, "csv"))))[1]["entry_q"], "4/3")

    def test_failed_export_preserves_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, output = Path(tmp)/"bad.xml", Path(tmp)/"review.csv"
            output.write_text("existing review")
            source.write_text(DEMO.read_text().replace("<backup><duration>24", "<backup><duration>25"))
            result = run(source, "-o", output)
            self.assertEqual(result.returncode, 2)
            self.assertIn("backup", result.stderr)
            self.assertEqual(output.read_text(), "existing review")
            source.write_bytes(DEMO.read_bytes())
            self.assertEqual(run(source, "-o", source).returncode, 2)
            self.assertEqual(source.read_bytes(), DEMO.read_bytes())

    def test_input_contract(self):
        for score in ("<score-timewise/>", "<score-partwise/>", "<broken>"):
            with self.subTest(score=score), tempfile.TemporaryDirectory() as tmp:
                file = Path(tmp) / "score.xml"
                file.write_text(score)
                self.assertEqual(run(file).returncode, 2)
        self.assertEqual(run(DEMO, "--part", "bad-id").returncode, 2)

    def test_mxl_missing_score(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "bad.mxl"
            with zipfile.ZipFile(file, "w") as z:
                z.writestr("META-INF/container.xml", '<container><rootfiles><rootfile full-path="lost.xml"/></rootfiles></container>')
            result = run(file)
            self.assertEqual(result.returncode, 2)
            self.assertIn("lost.xml", result.stderr)


if __name__ == "__main__":
    unittest.main()

class SparseTiming(unittest.TestCase):
    def test_cue_inside_empty_metered_bar(self):
        out = run(DEMO.with_name("sparse.musicxml"), "--format", "json", "--timing")
        self.assertEqual(out.returncode, 0, out.stderr)
        row = json.loads(out.stdout)[-1]
        self.assertEqual((row['mark'], row['entry_bar'], row['wait_q']), ('A', 2, '2'))

    def test_bad_encoding_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'bad.musicxml'
            p.write_bytes(b'<?xml version="1.0" encoding="NotAnEncoding"?><x/>')
            result = run(p)
            self.assertEqual(result.returncode, 2)
            self.assertNotIn('Traceback', result.stderr)
