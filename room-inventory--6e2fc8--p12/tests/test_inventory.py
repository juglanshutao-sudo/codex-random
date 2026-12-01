import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from loom import ManuscriptError, compare, load, reading, shift, validate, visible
from press import plates


class Authoring(unittest.TestCase):
    def setUp(self):
        self.story = {
            "format": "room-inventory/1", "title": "行李", "imprint": "手抄稿",
            "phase": 0, "titles": {"0": "晨", "1": "暮"},
            "lexicon": {"物": ["匙", "齿", "环"], "声": ["响", "停"]},
            "stanzas": [{"place": "门", "lines": [r"匙{物|匙}{!匙}，{声|响}。\{钥匙\}"]}],
        }

    def test_six_readings_hand_transcribed(self):
        oracle = [
            "匙匙匙，响。{钥匙}", "匙齿匙，停。{钥匙}", "匙环匙，响。{钥匙}",
            "匙匙匙，停。{钥匙}", "匙齿匙，响。{钥匙}", "匙环匙，停。{钥匙}",
        ]
        for stride in range(-17, 18):
            result = shift(validate(self.story), stride)
            self.assertEqual(visible(result["stanzas"][0]["lines"][0], result), oracle[stride % 6])
            self.assertEqual(shift(result, -stride), self.story)

    def test_escaped_values_across_classes_and_gloss(self):
        self.story["lexicon"]["物"] = [r"私|藏", "关{节}", "反\\面"]
        self.story["lexicon"]["声"] = ["反\\面", "停"]
        self.story["stanzas"][0]["lines"] = [r"{物|私\|藏}/{声|反\\面}/{!反\\面\|藏}"]
        expected = [r"私|藏/反\面/反\面|藏", r"关{节}/停/反\面|藏", r"反\面/反\面/反\面|藏"]
        for i, line in enumerate(expected):
            moved = shift(validate(self.story), i)
            self.assertEqual(visible(moved["stanzas"][0]["lines"][0], moved), line)
            self.assertEqual(shift(moved, -i), self.story)

    def test_bad_input_names_line_and_slot(self):
        for bad in ["{物|钟}", "{无|匙}", "{物|匙", "{物|}", "匙}", r"匙\Q", "{!a|b}"]:
            self.story["stanzas"][0]["lines"] = [bad]
            with self.assertRaisesRegex(ManuscriptError, "第 1 节第 1 行"):
                validate(self.story)

    def test_reject_ambiguous_ring_and_duplicate_keys(self):
        self.story["lexicon"]["物"][0] = "齿"
        with self.assertRaisesRegex(ManuscriptError, "重复词"):
            validate(self.story)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "a.json"
            path.write_text('{"format": 1, "format": 2}', encoding="utf-8")
            with self.assertRaisesRegex(ManuscriptError, "重复字段"):
                load(path)

    def test_edit_saved_right_then_verify_detects_gloss_change(self):
        right = shift(self.story, 1)
        right["stanzas"][0]["lines"][0] += "。"
        report = compare(self.story, right, 1)
        self.assertFalse(report["forward_equal"] or report["inverse_equal"])
        self.assertNotEqual(report["source_sha256"], report["restored_sha256"])

    def test_author_new_work_long_lines_multiple_spreads_and_xml(self):
        self.story["stanzas"][0]["lines"] = [f"物证{i:02d} <&> " + "灯" * 34 for i in range(42)]
        docs = list(plates(self.story, shift(self.story, 1)))
        self.assertGreater(len(docs), 1)
        texts = ["".join(ET.fromstring(page).itertext()) for page in docs]
        for i in range(42):
            self.assertEqual(sum(t.count(f"物证{i:02d} <&>") for t in texts), 2)

    def test_edition_has_all_authored_lines_and_readings(self):
        left, right = load(ROOT / "room.json"), load(ROOT / "edition/right.json")
        self.assertTrue(compare(left, right, 1)["inverse_equal"])
        a, b = reading(left), reading(right)
        self.assertIn("公交图垫底，折痕穿过新家", a)
        self.assertIn("病历单垫底，折痕穿过你的名字", b)
        self.assertEqual(a.count("你留在桌面上的刀痕。"), 1)
        self.assertEqual(b.count("你留在桌面上的刀痕。"), 1)
        self.assertEqual(reading(right), (ROOT / "edition/right.txt").read_text(encoding="utf-8"))

    def test_cli_reopen_shift_export_reject_overwrite_and_recover(self):
        def run(*args):
            return subprocess.run([sys.executable, ROOT / "inventory.py", *args], capture_output=True, text=True)

        with tempfile.TemporaryDirectory() as tmp:
            target, folder = Path(tmp) / "a.json", Path(tmp) / "prints"
            self.assertEqual(run("shift", ROOT / "room.json", target).returncode, 0)
            body = target.read_bytes()
            self.assertEqual(run("shift", target, target).returncode, 2)
            self.assertEqual(target.read_bytes(), body)
            self.assertEqual(run("verify", target, ROOT / "room.json", "--by", "-1").returncode, 0)
            self.assertEqual(run("verify", target, ROOT / "room.json", "--by", "1").returncode, 1)
            self.assertEqual(run("export", target, folder, "--by", "-1").returncode, 0)
            self.assertEqual(run("export", target, folder).returncode, 2)
            self.assertEqual(load(folder / "right.json"), load(ROOT / "room.json"))
            bad = json.loads(target.read_text(encoding="utf-8"))
            bad["title"] = "长" * 40
            target.write_text(json.dumps(bad), encoding="utf-8")
            fresh = folder.parent / "new"
            self.assertEqual(run("export", target, fresh).returncode, 2)
            self.assertFalse(fresh.exists())
            self.assertEqual(run("read", target).returncode, 0)


if __name__ == "__main__":
    unittest.main()
