import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from loom import load, shift
from press import paginate, wrap, units


class ChineseTypesetting(unittest.TestCase):
    def test_golden_breaks_for_opening_closing_and_couplets(self):
        cases = [
            ("水"*26 + "，灯灭。", ["水"*25, "水，灯灭。"]),
            ("水"*25 + "「家」", ["水"*25, "「家」"]),
            ("灯"*24 + "她。」天亮", ["灯"*24, "她。」天亮"]),
            ("水"*25 + "……天亮", ["水"*25, "……天亮"]),
            ("水"*25 + "——天亮", ["水"*25, "——天亮"]),
        ]
        for source, wanted in cases:
            self.assertEqual(wrap(source, 26), wanted)

    def test_long_run_keeps_text_and_width(self):
        source = "灯" + "！"*153 + "（" * 54 + "窗）"
        lines = wrap(source, 26)
        self.assertEqual("".join(lines), source)
        self.assertTrue(all(sum(units(c) for c in line) <= 26 for line in lines))

    def test_changed_length_stays_paired_across_pages(self):
        left = load(ROOT / "room.json")
        left["lexicon"] = {"物": ["瓦", "薄瓷碗，搁在「阁楼」……"]}
        left["stanzas"] = [{"place": "门", "lines": [f"第{i:02d}行 " + "{物|瓦}" * 7 for i in range(60)]}]
        right = shift(left, 1)
        pages = paginate(left, right)
        self.assertGreater(len(pages), 2)
        rows = [row for page in pages for row in page if row[1] == "line"]
        for i in range(60):
            id_ = f"第{i:02d}行 "
            record = [r for r in rows if r[2].startswith(id_)]
            self.assertEqual(len(record), 1)
            self.assertTrue(record[0][3].startswith(id_))
        self.assertTrue(all(257 <= y <= 813 for pg in pages for y, *_ in pg))
        self.assertEqual("".join(r[2] for r in rows), "".join(f"第{i:02d}行 " + "瓦"*7 for i in range(60)))
        self.assertEqual("".join(r[3] for r in rows), "".join(f"第{i:02d}行 " + "薄瓷碗，搁在「阁楼」……"*7 for i in range(60)))
        self.assertTrue(all(page[0][1] == "label" for page in pages))
