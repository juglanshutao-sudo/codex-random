from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import unittest
from cue_measure import export
from layout import arrange, measure

HERE = Path(__file__).resolve().parent

class Typography(unittest.TestCase):
    def test_graphemes_entities_and_unbreakable(self):
        self.assertEqual(measure("a&#769; &amp; 👩🏽‍💻 🇬🇧"), ([9], 4))
        self.assertEqual(arrange("high&nbsp;noon", 6, 2)[-1], "no-fit")
        self.assertEqual(arrange("somelongword", 4, 4)[-1], "no-fit")

    def test_preserve_two_unspaced_speaker_lines_with_inline_tags(self):
        for payload in ["-Coming?\n-Right here.", "<i>-Hello!</i>\n<i>-Hello.</i>",
                        "<b><v Ada>Hello.</v></b>\n<v Sam>Goodbye.</v>"]:
            with self.subTest(payload=payload):
                out, _, _, reason = arrange(payload, 80, 2)
                self.assertEqual((out, reason), (payload, "speaker-lines"))

    def test_spacing_and_cjk(self):
        self.assertEqual(arrange("再听一遍，试试看。", 10, 2)[0], "再听一遍，\n试试看。")
        self.assertEqual(arrange("言葉を\n選ぼう", 18, 2)[0], "言葉を選ぼう")
        self.assertEqual(arrange("we\nlisten", 20, 2)[0], "we listen")

    def test_no_stranded_punctuation_or_split_cluster(self):
        for text in ["《新书》出版啦。", "東京で、買う。", "看👩🏽‍💻工作。"]:
            formatted, _, _, reason = arrange(text, 8, 3)
            self.assertIsNone(reason)
            for line in formatted.splitlines():
                self.assertFalse(line.endswith("《"))
                self.assertNotIn(line[0], "》，、。")
                self.assertLessEqual(measure(line)[0][0], 8)

    def test_annotations_and_protected(self):
        value = "<v Mr Lee>Red <b>apples</b> &amp; tea."
        out, _, _, reason = arrange(value, 12, 2)
        self.assertIsNone(reason)
        self.assertEqual(re.findall(r"<[^>]+>|&amp;", value), re.findall(r"<[^>]+>|&amp;", out))
        self.assertEqual(" ".join(out.split()), value)
        for s in ["- Call me.\n- Sure.", "<ruby>東京<rt>とうきょう</rt></ruby>", "hello <00:00:01.000>there"]:
            self.assertEqual(arrange(s, 5, 2)[0], s)
            self.assertIsNotNone(arrange(s, 5, 2)[-1])

    def test_real_reopen_and_idempotence(self):
        source = (HERE / "examples/sintel-en.vtt").read_bytes()
        new, meta = export(source, 33, 2, 17)
        reopened, again = export(new, 33, 2, 17)
        self.assertEqual(new, reopened)
        self.assertEqual(meta["summary"]["cues"], 14)
        self.assertTrue(meta["summary"]["changed"])
        self.assertEqual(meta["input_sha256"], hashlib.sha256(source).hexdigest())
        self.assertEqual([i["timing"] for i in again["cues"]], [i["timing"] for i in meta["cues"]])
        self.assertEqual([line for line in new.splitlines() if b"-->" in line],
                         [line for line in source.splitlines() if b"-->" in line])

    def test_bom_crlf_header_notes_ids_settings(self):
        raw = ("\ufeffWEBVTT metadata\r\n\r\nNOTE here\r\nignored\r\n\r\n"
               "STYLE\r\n::cue {color: red;}\r\n\r\n服装\r\n00:00.000 --> 00:02.000 align:start"
               "\r\n漂亮的帽子，戴上吧。\r\n")
        new, rep = export(raw.encode(), 10, 2, 17)
        self.assertIn(b"::cue {color: red;}", new)
        self.assertIn(b"NOTE here\nignored", new)
        self.assertEqual(rep["cues"][0]["id"], "服装")
        self.assertIn(b"00:00.000 --> 00:02.000 align:start", new)

    def test_cli_error_and_bundle(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/"out"
            def cmd(src):
                return subprocess.run([sys.executable, HERE/"cue_measure.py", src, out],
                                      capture_output=True)
            bad = Path(tmp)/"bad.vtt"
            bad.write_text("WEBVTT\n\n00:09.000 --> 00:00.000\nHi")
            self.assertEqual(cmd(bad).returncode, 2)
            self.assertFalse(out.exists())
            self.assertEqual(cmd(HERE/"examples/mixed.vtt").returncode, 0)
            json.loads((out/"report.json").read_text())
            saved = (out/"captions.vtt").read_bytes()
            self.assertEqual(cmd(bad).returncode, 2)
            self.assertEqual(cmd(HERE/"examples/sintel-en.vtt").returncode, 2)
            self.assertEqual((out/"captions.vtt").read_bytes(), saved)

if __name__ == "__main__":
    unittest.main()
