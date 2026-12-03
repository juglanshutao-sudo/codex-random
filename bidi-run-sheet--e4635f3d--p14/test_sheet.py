import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from layout import build
from sheet import main, pick, replay, save_report


class LayoutTests(unittest.TestCase):
    def test_scalar_coordinates_and_reverse(self):
        r = build("משל 𞤀 𝄞 ٢!", "rtl", [6])
        for line in r["lines"]:
            for slot, j in enumerate(line["visual_to_logical"]):
                self.assertEqual(line["logical_to_visual"][j-line["start"]], slot)
                self.assertEqual(pick(r, f'visual:{r["chars"][j]["line"]}:{slot}'), r["chars"][j])
        for val in ("scalar:4", "byte:10", "utf16:5"):
            self.assertEqual(pick(r, val)["code"], "U+1E900")

    def test_line_l1_differs_from_paragraph(self):
        r = build("A אב  ג! B", "ltr", [6])
        self.assertEqual([r["chars"][i]["paragraph_level"] for i in (4,5)], [1,1])
        self.assertEqual([r["chars"][i]["line_level"] for i in (4,5)], [0,0])
        self.assertEqual(r["lines"][0]["visual_to_logical"], [0,1,3,2,4,5])

    def test_line_inherits_paragraph_context(self):
        r = build("A אב 123", "ltr", [5])
        self.assertEqual(r["chars"][5]["line_level"], 2)
        self.assertEqual(build("123", "ltr")["chars"][0]["line_level"], 0)

    def test_boundaries(self):
        for txt, count in [("",1),("\r\n",2),("\n\n",3),("A\u2028B",2),("x\u2028",2)]:
            self.assertEqual(len(build(txt)["lines"]), count)
        r = build("א\r\nA\u2028ב\u2029")
        self.assertEqual([p["base_level"] for p in r["paragraphs"]], [1,0,0])
        self.assertEqual([x["start"] for x in r["lines"]], [0,3,5,7])
        with self.assertRaisesRegex(ValueError, "CRLF"):
            build("A\r\nB", cuts=[2])

    def test_x9_and_isolate_scopes(self):
        r = build("\u2069\u2067א\u2066x\u2069\u202b\u2060\n\u2069")
        p = r["paragraphs"][0]
        self.assertEqual(p["orphan_pdi"], [0])
        self.assertEqual([(s["open"],s["pdi"],s["end"]) for s in p["isolates"]], [(1,None,9),(3,5,6)])
        self.assertEqual(r["paragraphs"][1]["orphan_pdi"], [9])
        self.assertTrue(r["chars"][1]["bidi_control"])
        for j in (6,7):
            self.assertTrue(r["chars"][j]["x9_removed"])
            self.assertIsNone(r["chars"][j]["visual"])
            self.assertNotIn(j,r["lines"][0]["visual_to_logical"])

    def test_error_recovery_and_replay(self):
        with tempfile.TemporaryDirectory() as temp:
            src, out = Path(temp)/"sample.txt", Path(temp)/"sample.json"
            src.write_bytes("A\r\nא🙂".encode())
            cmd = ["inspect",str(src),"--save",str(out)]
            def call(args):
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    return main(args)
            self.assertEqual(call(cmd+["--breaks","2"]), 2)
            self.assertFalse(out.exists())
            self.assertEqual(call(cmd+["--breaks","4"]), 0)
            first = out.read_bytes()
            self.assertEqual(replay(str(out))["input"]["text"],"A\r\nא🙂")
            self.assertEqual(call(cmd+["--pick","visual:9:99"]), 2)
            self.assertEqual(out.read_bytes(),first)
            src.write_bytes(b"\xff")
            self.assertEqual(call(cmd), 2)
            self.assertEqual(out.read_bytes(),first)
            saved = json.loads(first)
            saved["chars"][0]["line_level"] = 8
            save_report(out,saved)
            self.assertEqual(call(["replay",str(out)]), 2)

    def test_illegal_breaks(self):
        for cuts in ([0], [3], [1,1], [2,1], [-1]):
            with self.subTest(cuts=cuts), self.assertRaises(ValueError):
                build("abc",cuts=cuts)


if __name__ == "__main__":
    unittest.main(verbosity=2)
