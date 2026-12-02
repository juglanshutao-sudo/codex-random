from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cueparts import render
from part_model import make_part, read_play

SAMPLE = ROOT / "examples/quay.xml"
NS = 'xmlns="http://www.tei-c.org/ns/1.0"'


class PartTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def xml(self, body):
        path = self.dir / "test.xml"
        path.write_text(f"<TEI {NS}><text><body>{body}</body></text></TEI>", encoding="utf-8")
        return path

    def cli(self, *args):
        return subprocess.run([sys.executable, str(ROOT / "cueparts.py"), *args], capture_output=True, text=True)

    def test_scene_reset_and_fallback_refs(self):
        path = self.xml('<div type="act"><sp who="#x"><p>Old.</p></sp></div>'
                        '<div type="act"><sp who="#y"><p>New.</p></sp></div>')
        result = make_part(read_play(path), ["y"], 3)["scenes"][0]
        self.assertIsNone(result["parts"][0]["cue"])
        self.assertEqual(result["parts"][0]["id"], "scene2/sp1")

    def test_mixed_content_actions_and_anonymous_cue(self):
        path = self.xml('<sp><speaker>客</speaker><p>取<hi>灯</hi>回家！<stage>落水</stage></p></sp>'
                        '<sp who="#葉"><p>来了。<lb/>拿着。</p></sp>')
        card = make_part(read_play(path), ["葉"], 3)["scenes"][0]["parts"][0]
        self.assertEqual(card["cue"]["text"], "灯回家！")
        self.assertEqual(card["directions"], ["落水"])
        self.assertEqual(len(card["lines"]), 2)

    def test_short_original_cue_and_unicode(self):
        path = self.xml('<sp who="#a"><p>Saw Jean-Luc.</p></sp><sp who="#c"><p>Jean‑Luc!</p></sp>'
                        '<sp who="#b"><p>It’s him.</p></sp>')
        c = make_part(read_play(path), ["b"], 5)["scenes"][0]["parts"][0]
        self.assertEqual(c["cue"]["text"], "Jean‑Luc!")
        self.assertEqual([s["speech"] for s in c["also_at"]], [1])

    def test_joint_roles_deduplicated_and_in_play_order(self):
        result = make_part(read_play(SAMPLE), ["#jean-luc", "ines", "ines"], 3)
        selected = [c["id"] for s in result["scenes"] for c in s["parts"]]
        self.assertEqual(selected, ["q01", "q03", "q05", "q06", "q08", "r01", "r02", "r03", "b01"])
        self.assertEqual(list(result["roles"]), ["jean-luc", "ines"])

    def test_escaped_markup_and_stage_exclusion(self):
        part = make_part(read_play(SAMPLE), ["ines"], 3)
        html = render(part)
        self.assertIn("&lt;west&gt; &amp; wait.", html)
        self.assertNotIn("<west>", html)
        self.assertNotIn("copyist", html)
        self.assertNotIn("I have one order", html)
        self.assertIn("Give us one more minute.", html)

    def test_output_is_stable_and_survives_failed_retry(self):
        a, b = self.dir/"a", self.dir/"b"
        for out in a, b:
            r = self.cli("build", SAMPLE, "--role", "ines", "--out", out)
            self.assertEqual(r.returncode, 0, r.stderr)
        for name in ("part.html", "cues.json"):
            self.assertEqual((a/name).read_bytes(), (b/name).read_bytes())
        before = (a/"part.html").read_bytes()
        r = self.cli("build", SAMPLE, "--role", "watch", "--out", a)
        self.assertEqual(r.returncode, 2)
        self.assertEqual((a/"part.html").read_bytes(), before)

    def test_invalids_leave_no_output(self):
        for role, cue, reason in [("missing", "3", "listed role"), ("ines", "0", "length"),
                                  ("ines", "33", "length")]:
            with self.subTest(role=role, cue=cue):
                out = self.dir/"out"
                r = self.cli("build", SAMPLE, "--role", role, "--cue", cue, "--out", out)
                self.assertEqual(r.returncode, 2)
                self.assertIn(reason, r.stderr)
                self.assertFalse(out.exists())

    def test_rejects_ambiguous_source_and_unresolved_readings(self):
        for text, reason in [('<sp xml:id="a"/><sp xml:id="a"/>', "duplicate"),
                             ('<sp who="other.xml#p"/>', "local"),
                             ('<sp><p><choice><orig>x</orig><reg>y</reg></choice></p></sp>', "resolve")]:
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError, reason):
                read_play(self.xml(text))

    def test_stage_editions(self):
        for template in ('<stage>{}</stage><sp who="#a"><p>End.</p></sp>',
                         '<sp><p>Go.<stage>{}</stage></p></sp><sp who="#a"><p>End.</p></sp>',
                         '<sp who="#a"><p>Go.<stage>{}</stage></p></sp>'):
            for undecided in ("app", "choice", "gap"):
                with self.subTest(template=template, tag=undecided), self.assertRaisesRegex(ValueError, undecided):
                    read_play(self.xml(template.format("Exit <" + undecided + "/>.")))
            part = make_part(read_play(self.xml(template.format("Exit <hi>east</hi><note>hidden</note>."))), ["a"], 3)
            self.assertIn("Exit east.", render(part))
            self.assertNotIn("hidden", render(part))

    def test_unique_cue_extension_and_identical_lines(self):
        xml = '<sp><p>Wait at dawn.</p></sp><sp><p>Go at dawn.</p></sp><sp who="#a"><p>Yes!</p></sp>'
        for cap, expected, duplicates in [(2, "at dawn.", 1), (3, "Go at dawn.", 0)]:
            card = make_part(read_play(self.xml(xml)), ["a"], 1, cap)["scenes"][0]["parts"][0]
            self.assertEqual(card["cue"]["text"], expected)
            self.assertEqual(len(card["also_at"]), duplicates)
        card = make_part(read_play(self.xml(xml.replace("Wait", "Go"))), ["a"], 1, 32)["scenes"][0]["parts"][0]
        self.assertEqual(len(card["also_at"]), 1)

    def test_xml_validation(self):
        path = self.dir/"bad.xml"
        for text, error in [("<TEI/>", ValueError), ("<!DOCTYPE x><x/>", ValueError),
                            ("<TEI>", ET.ParseError)]:
            path.write_text(text, encoding="utf-8")
            with self.assertRaises(error):
                read_play(path)

    def test_no_attributed_sp_diagnosis(self):
        p = self.xml('<castList><castItem><role xml:id="extra">Extra</role></castItem></castList>'
                     '<sp who="#a"><p>Hello</p></sp>')
        with self.assertRaisesRegex(ValueError, "no attributed"):
            make_part(read_play(p), ["extra"], 3)


if __name__ == "__main__":
    unittest.main()
