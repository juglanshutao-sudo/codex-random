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

    def one_line(self, source, draft, stride=0):
        self.left["stanzas"][0]["lines"] = [source]
        self.right["stanzas"][0]["lines"] = [draft]
        return collate(self.left, self.right, stride)

    def test_protected_insertion_and_deletion_keep_context_in_both_directions(self):
        source = "信封里的{!账本}还在。"
        draft = "夹页新记{!收据}一张，" + source
        for left, right, fixed, edit in [
            (source, draft, "原5–6／副14–15", "原∅／副5–6　添入"),
            (draft, source, "原14–15／副5–6", "原5–6／副∅　删去"),
        ]:
            proof = self.one_line(left, right)
            self.assertIn(fixed + "　保留原字　账本", proof)
            self.assertIn(edit + " · 保护　收据", proof)
            self.assertNotIn("保护区改字", proof)
            self.assertNotIn("底字改动", proof)

    def test_expected_shift_anchors_and_actual_edits_with_supplementary_character(self):
        left = "🐟{物|灯}{!甲}{物|长明灯}{!蜡}末"
        right = "🐟{物|灯}{物|长明灯}{!甲}{物|蜡烛}{!雪}末"
        proof = self.one_line(left, right, 1)
        for row in ["原∅／副2　添入 · 物　灯", "原2／副3–5　按环换词 · 物　灯 → 长明灯",
                    "原3／副6　保留原字　甲", "原4–6／副7–8　按环换词 · 物　长明灯 → 蜡烛",
                    "原7／副9　保护区改字　蜡 → 雪"]:
            self.assertIn(row, proof)
        inverse = self.one_line(right, left, -1)
        self.assertIn("原2／副∅　删去 · 物　灯", inverse)
        self.assertIn("原9／副7　保护区改字　雪 → 蜡", inverse)

    def test_same_reading_manual_override_beats_unrelated_same_class(self):
        proof = self.one_line("开{物|灯}关", "开{物|蜡烛}{物|灯}关", 1)
        self.assertIn("原2／副4　另行改词（依原词环应为「长明灯」） · 物　灯 → 灯", proof)
        self.assertIn("原∅／副2–3　添入 · 物　蜡烛", proof)

    def test_duplicate_words_use_surrounding_text_and_true_edits(self):
        source = "左{!灯}阴面{!灯}右{!结}"
        draft = "左{!灯}蓝纸{!票}阴面{!灯}右{!解}"
        proof = self.one_line(source, draft)
        for row in ["原2／副2　保留原字　灯", "原∅／副5　添入 · 保护　票",
                    "原5／副8　保留原字　灯", "原7／副10　保护区改字　结 → 解"]:
            self.assertIn(row, proof)
        ambiguous = self.one_line("{!同}{!同}", "{!同}{!同}{!同}")
        self.assertIn("原∅／副3　添入 · 保护　同", ambiguous)

    def test_long_repeated_line_preserves_every_known_position(self):
        repeated = "折{!票}" * 600
        proof = self.one_line(repeated + "归{!账}", repeated + "添{!纸}归{!账}")
        self.assertEqual(proof.count("保留原字　票"), 600)
        self.assertIn("原∅／副1202　添入 · 保护　纸", proof)
        self.assertIn("原1202／副1204　保留原字　账", proof)
