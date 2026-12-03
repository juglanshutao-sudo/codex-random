"""Printed-edition checks use Matplotlib, NumPy and Poppler's pdftotext."""
import copy
import io
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET

from matplotlib import pyplot as plt

from make_score import CJK_FONT, plan, printed_number, write_score
from render import load_scores, SCORES, validate


def tidal_score(nodes=43):
    p = copy.deepcopy(load_scores(SCORES)[2])
    p.update(slug="tidal-walk", title="Tidal Walk", subtitle="High bank to low water",
             rows=[[-10, -12, .5, 36], [-12, 17, .45, 23]])
    p["path"] = [[30*i/(nodes-1), round(-7+.28*i, 3), round(-15+.8*i, 3),
                  round(-8+.28*i, 3), round(-9+.7*i, 3)] for i in range(nodes)]
    p["guide"] = [[i*.52, f"CALL-{i:02d}  Turn toward the far bank and let the right hand follow the listener. " * 2]
                  for i in range(19)]
    p["guide"].insert(1, [0.12345678901234567, " ".join(f"beat{k:03d}" for k in range(460)) + " END-PASSAGE"])
    p["guide"].append([29, "Follow the post.\n" + "riverbend"*34 + " END-OF-WALK"])
    validate(p)
    return p


def high_bank_score():
    p = tidal_score(7)
    p.update(slug="high-bank", title="High Bank")
    p["path"] = [[0, 2, 28, 4, 34], [1.001, 3, 41, 3, 48], [1.002, 5, 40, 5, 44], [30, 6, 38, 6, 40]]
    p["rows"] = [[-2, 30, .4, 20]]
    p["guide"] = [[1.001, " ".join(f"pulse{i:03d}" for i in range(580)) + " FINAL-HOLD"]]
    validate(p)
    return p


def pdf_text(pdf):
    data = subprocess.check_output(["pdftotext", "-layout", str(pdf), "-"]).decode()
    return data.rstrip("\f").split("\f")


class PrintTests(unittest.TestCase):
    def test_issued_edition_keeps_three_complete_main_sheets(self):
        with tempfile.TemporaryDirectory() as temp:
            pdf = Path(temp)/"score.pdf"
            pieces = load_scores(SCORES)
            write_score(pieces, pdf)
            pages = pdf_text(pdf)
            self.assertEqual(len(pages), 3)
            for p, page in zip(pieces, pages):
                self.assertIn("WALKING KEYFRAMES", page)
                self.assertIn("PERFORMANCE CUES", page)
                self.assertIn(p["title"], page)
                self.assertIn("1 OF 1", page)
                self.assertIn(printed_number(p["path"][-1][0]), page)

    def test_off_axis_map_contains_every_post_and_both_actors(self):
        for p in (tidal_score(), high_bank_score()):
            fig = plt.figure()
            ax = plan(fig, p, True)
            lower, upper = ax.get_ylim()
            for y in [row[1] for row in p["rows"]] + [v[i] for v in p["path"] for i in (2, 4)]:
                self.assertLess(lower, y)
                self.assertGreater(upper, y)
            plt.close(fig)

    def test_dense_coordinates_and_cues_survive_the_pdf(self):
        with tempfile.TemporaryDirectory() as temp:
            pdf = Path(temp)/"score.pdf"
            p = tidal_score()
            write_score([p], pdf)
            pages = pdf_text(pdf)
            self.assertIn("43 timed positions on sheets 2", pages[0])
            self.assertNotIn("WALKING KEYFRAMES", pages[0])
            tables = [page for page in pages if "Walking keyframes" in page]
            self.assertEqual(len(tables), 3)
            rows = [line.split() for page in tables for line in page.splitlines()
                    if line.split() and line.split()[0].isdigit()]
            for i, frame in enumerate(p["path"]):
                self.assertEqual(rows[i], [str(i+1)] + [printed_number(x) for x in frame])
            self.assertEqual(len(rows), len(p["path"]))
            cue_text = "".join(pages[4:])
            for k in range(460):
                self.assertEqual(cue_text.count(f"beat{k:03d}"), 1)
            self.assertIn("END-OF-WALK", pages[-1])
            self.assertIn("continued", cue_text)
            # Inspect actual printed word boxes, including last lines and columns.
            raw = subprocess.check_output(["pdftotext", "-bbox", str(pdf), "-"])
            tree = ET.parse(io.BytesIO(raw))
            for page in tree.findall(".//{*}page"):
                w, h = (float(page.attrib[s]) for s in ["width", "height"])
                for word in page.findall(".//{*}word"):
                    self.assertGreaterEqual(float(word.attrib["xMin"]), 0, word.text)
                    self.assertLessEqual(float(word.attrib["xMax"]), w-10, word.text)
                    self.assertLessEqual(float(word.attrib["yMax"]), h-10, word.text)

    @unittest.skipUnless(CJK_FONT and shutil.which("pdftocairo"), "requires CJK font and pdftocairo")
    def test_unspaced_chinese_cue_in_last_sheet(self):
        p = high_bank_score()
        phrase = "听回声经过栏杆。"
        p["guide"] = [[1.001, phrase*220 + "终曲。"]]
        with tempfile.TemporaryDirectory() as temp:
            pdf = Path(temp)/"score.pdf"
            write_score([p], pdf)
            pages = pdf_text(pdf)
            self.assertGreaterEqual(len(pages), 3)
            self.assertIn("终曲。", pages[-1])
            # Collect only Chinese characters, dropping running page headers.
            actual = "".join(ch for ch in "".join(pages[1:]) if ord(ch) >= 0x3000)
            self.assertEqual(actual, p["guide"][0][1])

    def test_short_path_with_one_long_instruction(self):
        with tempfile.TemporaryDirectory() as temp:
            pdf = Path(temp)/"score.pdf"
            write_score([high_bank_score()], pdf)
            pages = pdf_text(pdf)
            self.assertIn("WALKING KEYFRAMES", pages[0])
            self.assertIn("1.001", pages[0])
            self.assertIn("1.002", pages[0])
            self.assertGreaterEqual(len(pages), 3)
            self.assertIn("FINAL-HOLD", pages[-1])
            text = "".join(pages[1:])
            self.assertEqual(sum(text.count(f"pulse{i:03d}") for i in range(580)), 580)
            self.assertNotIn("PERCUSSION", text)


if __name__ == "__main__":
    unittest.main()
