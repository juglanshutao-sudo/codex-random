from pathlib import Path
import unittest
from galley import analyze

ROOT = Path(__file__).resolve().parents[1]


class ReviewCases(unittest.TestCase):
    def test_normalfont_literal_with_physical_wrap(self):
        source = (ROOT / "evidence/v2/backslash.idx").read_text()
        seen = analyze(source)["entries"][0]
        self.assertEqual(seen["levels"][0]["display"], r"\normalfont Note")
        self.assertEqual(seen["locators"][0]["lines"], [1, 2, 3])
        # The framed driver wraps around 1,000 bytes. Every other locator
        # remains single, making this one entry longer than a physical line.
        source = "\n".join(r"\indexentry{Note@\normalfont Note}{%d}" % p for p in range(1, 801, 2))
        wrapped = analyze(source)["entries"][0]["locators"]
        self.assertEqual([l["first"] for l in wrapped], [str(p) for p in range(1, 801, 2)])
        self.assertEqual(wrapped[-1]["lines"], [400])

    def test_same_name_same_locators_keep_original_sort_and_lines(self):
        source = (ROOT / "evidence/v3/paper-order.idx").read_text()
        for implicit in (True, False):
            entries = analyze(source, implicit)["entries"]
            self.assertEqual([e["levels"][0]["sort"] for e in entries],
                             ["alpha", "amp", "relay", "relay", "zebra"])
            self.assertEqual([r["line"] for r in entries[0]["records"]], [5, 8, 10])
            self.assertEqual([r["line"] for r in entries[-1]["records"]], [1, 3, 7])
            self.assertEqual(entries[3]["levels"][-1]["sort"], "deep")

    def test_two_styled_pages_and_aliases(self):
        source = "\n".join(r"\indexentry{key|emph}{%s}" % p for p in ["1", "01", "2", "02"])
        locs = analyze(source)["entries"][0]["locators"]
        self.assertEqual([l["lines"] for l in locs], [[1, 2], [3, 4]])
        self.assertEqual(locs[0]["style_group"], locs[1]["style_group"])
        self.assertIsNotNone(locs[0]["style_group"])
