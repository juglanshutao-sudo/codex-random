import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from fontTools.ttLib import TTCollection, TTFont

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "samples"
REGULAR = SAMPLES / "NotoSansThai-Regular.ttf"
BOLD = SAMPLES / "NotoSansThai-Bold.ttf"


def check(*args):
    result = subprocess.run([sys.executable, str(ROOT / "rollcall.py"), "--json", *map(str, args)],
                            capture_output=True, text=True)
    return result.returncode, json.loads(result.stdout)


class Delivery(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tmp = Path(temp.name)

    def test_original_family_and_repeated_argument(self):
        code, report = check(SAMPLES, REGULAR)
        self.assertEqual(code, 0)
        self.assertEqual([x["slot"] for x in report["faces"]], ["Bold", "Regular"])
        self.assertEqual(report["faces"][0]["names"]["6"], "NotoSansThai-Bold")

    def test_identical_bytes_classified_as_duplicate_file(self):
        shutil.copy(REGULAR, self.tmp / "alternate.ttf")
        code, report = check(self.tmp, REGULAR)
        self.assertEqual(code, 0)
        self.assertEqual({i["code"] for i in report["findings"]}, {"file.duplicate"})
        self.assertEqual(len(report["faces"]), 1)
        self.assertEqual(len(report["files"][0]["paths"]), 2)
        self.assertEqual(check("--strict", self.tmp, REGULAR)[0], 1)

    def test_different_content_with_same_names_still_collides(self):
        path = self.tmp / "revision.ttf"
        with TTFont(REGULAR) as font:
            font["head"].fontRevision = 11.25
            font.save(path)
        code, report = check(path, REGULAR)
        self.assertEqual(code, 1)
        self.assertEqual({i["code"] for i in report["findings"]}, {"slot.overlap", "ps.collision"})

    def localized(self, filename, ps, french_or_chinese):
        path = self.tmp / filename
        with TTFont(REGULAR) as font:
            for name_id in (1, 6):
                font["name"].removeNames(nameID=name_id)
                font["name"].setName(ps, name_id, 3, 1, 0x409)
            language, local = french_or_chinese
            font["name"].setName(local, 1, 3, 1, language)
            font.save(path)
        return path

    def test_same_chinese_id1_in_distinct_english_families(self):
        a = self.localized("a.ttf", "Alpha", (0x804, "本地家族"))
        b = self.localized("b.ttf", "Beta", (0x804, "本地家族"))
        code, report = check(a, b)
        self.assertEqual(code, 1)
        self.assertEqual([i["code"] for i in report["findings"]], ["slot.overlap"])
        self.assertIn("0x0804", report["findings"][0]["detail"])

    def test_unrelated_locales_never_share_a_slot(self):
        a = self.localized("a.ttf", "Alpha", (0x804, "Alias"))
        b = self.localized("b.ttf", "Beta", (0x40c, "Alias"))
        self.assertEqual(check(a, b)[0], 0)


    def test_locale_views_compare_ttc_and_loose_file_without_guessing(self):
        zh = self.localized("zh.ttf", "Alpha", (0x804, "共同"))
        peer = self.localized("peer.ttf", "Beta", (0x804, "共同"))
        other = self.localized("fr.ttf", "Gamma", (0x40c, "Nom"))
        coll = self.tmp / "collection.ttc"
        with TTFont(zh) as a, TTFont(other) as b:
            group = TTCollection()
            group.fonts = [a, b]
            group.save(coll)
        code, report = check("--locale", "3:0x804", "--locale", "3:0x409", coll, peer)
        self.assertEqual(code, 1)
        chinese, english = report["locale_views"]
        self.assertEqual(chinese["families"], [dict(family="共同", slots={"Regular": [f"{coll}#0", f"{peer}#0"]})])
        self.assertEqual([u["face"] for u in chinese["unresolved"]], [f"{coll}#1"])
        self.assertEqual(chinese["unresolved"][0]["available"], ["3:0x0409", "3:0x040c"])
        self.assertEqual(len(english["families"]), 3)
        self.assertEqual(english["unresolved"], [])

    def test_ambiguous_encodings_have_no_single_family_owner(self):
        path = self.localized("ambiguous.ttf", "Alpha", (0x804, "甲"))
        with TTFont(path) as font:
            font["name"].setName("乙", 1, 3, 10, 0x804)
            revised = self.tmp / "variants.ttf"
            font.save(revised)
        _, report = check("--locale", "3:0x804", revised)
        view = report["locale_views"][0]
        self.assertEqual(view["families"], [])
        self.assertEqual(set(view["unresolved"][0]["families"]), {"甲", "乙"})

    def test_collection_indices_and_real_face_count(self):
        path = self.tmp / "kit.ttc"
        with TTFont(REGULAR) as regular, TTFont(BOLD) as bold:
            collection = TTCollection()
            collection.fonts = [regular, bold]
            collection.save(path)
        code, report = check(path)
        self.assertEqual(code, 0)
        self.assertEqual([x["id"] for x in report["faces"]], [f"{path}#0", f"{path}#1"])

    def test_invalid_font_is_input_error_and_valid_peer_survives(self):
        bad = self.tmp / "bad.ttf"
        bad.write_bytes(b"OTTO")
        code, report = check(bad, REGULAR)
        self.assertEqual(code, 2)
        self.assertEqual(len(report["faces"]), 1)
        self.assertEqual(report["input_errors"][0]["path"], str(bad))

    def test_empty_directory_reports_json(self):
        code, report = check(self.tmp)
        self.assertEqual(code, 2)
        self.assertTrue(report["input_errors"])

    def test_legacy_and_typographic_families_are_separate(self):
        path = self.tmp / "light.ttf"
        with TTFont(REGULAR) as font:
            for record in font["name"].names:
                if record.nameID in (1, 6):
                    value = {1:"Noto Sans Thai Light", 6:"NotoSansThai-Light"}[record.nameID]
                    record.string = value.encode(record.getEncoding())
            font["name"].setName("Noto Sans Thai", 16, 3, 1, 1033)
            font["name"].setName("Light", 17, 3, 1, 1033)
            font["OS/2"].fsSelection &= ~64
            font.save(path)
        code, report = check(REGULAR, path)
        self.assertEqual(code, 0)
        face = next(f for f in report["faces"] if f["id"] == f"{path}#0")
        self.assertEqual(face["names"]["17"], "Light")

    def test_oblique_independent_but_incompatible_regular_bit_detected(self):
        path = self.tmp / "bits.otf"
        with TTFont(BOLD) as font:
            font["OS/2"].version = 4
            font["OS/2"].fsSelection |= 512
            font.save(path)
            self.assertEqual(check(path)[0], 0)
            font["OS/2"].fsSelection |= 65
            font.save(path)
        code, report = check(path)
        self.assertEqual(code, 1)
        self.assertEqual({i["code"] for i in report["findings"]}, {"style.regular", "style.italic"})

    def test_invalid_postscript_chars_and_missing_id(self):
        path = self.tmp / "bad.ttf"
        with TTFont(BOLD) as font:
            font["name"].removeNames(nameID=1)
            font["name"].removeNames(nameID=6)
            font["name"].setName("Bad/Name", 6, 3, 1, 1033)
            font.save(path)
        code, report = check(path)
        self.assertEqual(code, 1)
        self.assertEqual({i["code"] for i in report["findings"]}, {"name.missing", "ps.invalid"})

    def test_localized_id6_conflict_warning_can_gate_ci(self):
        path = self.tmp / "different.ttf"
        with TTFont(BOLD) as font:
            font["name"].setName("Different-PS", 6, 3, 1, 1036)
            font.save(path)
        self.assertEqual(check(path)[0], 0)
        self.assertEqual(check("--strict", path)[0], 1)


if __name__ == "__main__":
    unittest.main()
