import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from sheet import group_parts, print_page_rule, render
from sides import inventory, packet, parse

ROOT = Path(__file__).resolve().parents[1]
DRAFT = ROOT / "examples/last-ferry.fountain"


def run_cli(*args):
    return subprocess.run([sys.executable, str(ROOT / "sides.py"), *map(str, args)],
                          capture_output=True, text=True)


def fixture(script):
    return parse(("INT. ROOM\n\n" + script).splitlines())


class SidesCheck(unittest.TestCase):
    def test_exact_source_line_oracle(self):
        original = DRAFT.read_text().splitlines()
        scenes, warnings = parse(original)
        self.assertEqual(warnings, [])
        role, pages = packet(scenes, "lin", ["12a", "12"])
        self.assertEqual(role, "Lin")
        self.assertEqual([p["scene"] for p in pages], ["12", "12A"])
        got = [[[(v["purpose"], v["cue_line"], [r["line"] for r in v["lines"]])
                 for v in b["cues"] + b["voices"]] for b in p["beats"]] for p in pages]
        expected = [[[("cue", 9, [11]), ("role", 13, [14, 15])],
                     [("cue", 17, [18]), ("role", 20, [21])]],
                    [[("role", 28, [29, 30])],
                     [("cue", 32, [34]), ("role", 36, [37]), ("together", 39, [40])]]]
        self.assertEqual(got, expected)
        for p in pages:
            for b in p["beats"]:
                for v in b["cues"] + b["voices"]:
                    for row in v["lines"]:
                        self.assertEqual(row["text"], original[row["line"]-1])

    def test_second_voice_and_two_cues(self):
        scenes, _ = fixture("ADA\nLeft.\n\nBEA^\nRight.\n\n@Liu\nBoth?")
        _, pages = packet(scenes, "bea", [])
        beat = pages[0]["beats"][0]
        self.assertEqual([v["purpose"] for v in beat["voices"]], ["together", "role"])
        self.assertEqual(beat["cues"], [])
        _, pages = packet(scenes, "liu", [])
        self.assertEqual([v["speaker"] for v in pages[0]["beats"][0]["cues"]], ["ADA", "BEA"])

    def test_consecutive_target_and_action_boundaries(self):
        scenes, _ = fixture("ADA\nHere.\n\nADA\nStill here.\n\nBEA\nHidden.\n\n"
                            "!a train arrives\n\nADA\nNow?")
        self.assertEqual([b["cues"] for b in packet(scenes, "ada", [])[1][0]["beats"]], [[], [], []])

    def test_notes_warnings_and_privacy(self):
        scenes, warnings = parse((ROOT/"examples/ambiguities.fountain").read_text().splitlines())
        self.assertEqual([(w["line"], w["code"]) for w in warnings],
                         [(3,"unpaired_dual"), (6,"ambiguous_caps"), (18,"unclosed_note")])
        self.assertEqual(list(inventory(scenes)), ["radio","ari"])
        pages = packet(scenes, "ari", [])[1]
        payload = json.dumps(pages)
        for secret in ["witness","water falls","stay private","second hand"]:
            self.assertNotIn(secret, payload)
        self.assertEqual([b["cues"] for b in pages[0]["beats"]], [[], []])

    def test_unknown_ids_and_roles_and_empty_scenes(self):
        scenes, _ = parse(DRAFT.read_text().splitlines())
        for role, numbers in [("ROAD", []), ("lin", ["99"]), ("lin", ["17"])]:
            with self.subTest(role=role, numbers=numbers), self.assertRaises(ValueError):
                packet(scenes, role, numbers)

    def test_bad_scene_boundaries_and_duplicate_ids(self):
        for src in ["no heading", "INT. ROOM\nADA\nHello",
                    "INT. ONE #10#\n\nEXT. TWO #10#"]:
            with self.subTest(src=src), self.assertRaises(ValueError):
                parse(src.splitlines())

    def test_escape_html_and_unicode(self):
        scenes, _ = fixture("@安宁 (V.O.)\n<script>test</script>\n\n@安宁\n 好。")
        role, pages = packet(scenes, "安宁", [])
        html = render(dict(role=role, pages=pages, source="<s>.fountain", sha256="a"*64))
        self.assertNotIn("<script>", html)
        self.assertIn("&lt;script&gt;test&lt;/script&gt;", html)
        self.assertIn("安宁 (V.O.)", html)
        self.assertIn(" 好。", html)

    def test_long_voice_round_trip_including_space_and_unbroken_unicode(self):
        for text in ["word  " * 310, "聲" * 777, "z" * 733, "i\t" * 509]:
            pair = [dict(speaker="A", lines=[dict(line=20, text=text, kind="spoken")]),
                    dict(speaker="B", lines=[dict(line=23,text="Same.",kind="spoken")])]
            parts = group_parts(pair)
            rows = [row for p in parts for row in p[0]["lines"]]
            self.assertEqual("".join(r["text"] for r in rows), text)
            self.assertEqual(rows[0]["start"], 1)
            self.assertEqual(rows[-1]["end"], len(text))
            for prev, nxt in zip(rows, rows[1:]):
                self.assertEqual(prev["end"] + 1, nxt["start"])
            for row in rows:
                self.assertEqual(row["text"],text[row["start"]-1:row["end"]])
            self.assertTrue(all(p[1]["lines"] == [] for p in parts[1:]))

    def test_named_physical_page_rule_cannot_embed_input_markup(self):
        style = print_page_rule(3, 'Lin </style><script>', '23A', 'ab'*32)
        self.assertIn("@page side3", style)
        self.assertIn(".scene-3", style)
        self.assertNotIn("<script>", style)
        self.assertNotIn("</style>", style)

    def test_all_stored_output_and_idempotent_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "sides"
            args = ["export", DRAFT, "--role", "Lin", "--scenes", "12,12A", "--out", dest]
            first = run_cli(*args)
            self.assertEqual(first.returncode, 0, first.stderr)
            for f in ["index.json","sides.html"]:
                contents = (dest/f).read_bytes()
                self.assertEqual(contents, (ROOT/"demo"/f).read_bytes())
                for line in [b"locked case", b"manifest names", b"blue lamp", b"board still"]:
                    self.assertNotIn(line, contents)
            repeat = run_cli(*args)
            self.assertEqual(repeat.returncode, 2)
            self.assertIn("already exists", repeat.stderr)
            bad = run_cli("export", DRAFT, "--role", "Lin", "--scenes", "17", "--out", Path(tmp)/"bad")
            self.assertEqual(bad.returncode, 2)
            self.assertFalse((Path(tmp)/"bad").exists())


if __name__ == "__main__":
    unittest.main()
