import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from collation import collate
from loom import ManuscriptError, load, shift


class CopyDesk(unittest.TestCase):
    def setUp(self):
        self.left = load(ROOT / "room.json")
        self.left["lexicon"] = {"物": ["灯", "长明灯", "蜡烛"]}
        self.left["stanzas"] = [{"place": "桌", "lines": [r"灯{物|灯}、{!灯}。", "🐟"]}]
        self.right = shift(self.left, 1)

    def test_inclusive_coordinates_after_length_change(self):
        text = collate(self.left, self.right, 1)
        self.assertIn("§01.01　桌", text)
        self.assertIn("原2／副2–4　按环换词 · 物　灯 → 长明灯", text)
        self.assertIn("原4／副6　保留原字　灯", text)
        self.assertIn("§01.02　桌\n原　🐟\n　整行照录", text)

    def test_edits_to_both_protected_words_and_new_slots(self):
        self.right["stanzas"][0]["lines"][0] = "云{物|蜡烛}、{!光}。{物|灯}"
        text = collate(self.left, self.right, 1)
        for note in ["原1／副1　底字改动　灯 → 云", "依原词环应为「长明灯」",
                     "原4／副5　保护区改字　灯 → 光", "原∅／副7　添入 · 物　灯"]:
            self.assertIn(note, text)

    def test_inventory_change_and_unaligned_drafts(self):
        self.right["lexicon"]["物"].reverse()
        self.assertIn("词表差异 · 物", collate(self.left, self.right, 1))
        self.right["stanzas"][0]["lines"].append("。")
        with self.assertRaisesRegex(ManuscriptError, "节数或分行不同"):
            collate(self.left, self.right, 1)
