import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import ripples


class RipplesTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def make(self, name, files):
        root = self.root / name
        root.mkdir()
        for key, text in files.items():
            (root / key).parent.mkdir(parents=True, exist_ok=True)
            (root / key).write_text(text, encoding="utf-8")
        return root

    def pair(self, before, after):
        return ripples.compare(self.make("old", before), self.make("new", after))

    def test_shortest_diamond_cycle_and_unicode_locations(self):
        other = "long = { middle }\nmiddle = { -term }\nshort = 中{ -term }\nscreen = { long } / { short } / { page }\npage = { screen }\n"
        r = self.pair({"nested/a.ftl": "-term = A\n", "b.ftl": other},
                      {"renamed.ftl": "-term = B\n", "b.ftl": other})
        tree = r["routes"]["new"]["-term"]
        edges = r["graphs"]["new"]["edges"]
        self.assertEqual(edges[tree["screen"]]["to"], "short")
        self.assertEqual(edges[tree["short"]]["site"], {"file": "b.ftl", "line": 3, "column": 12})
        self.assertEqual(len(tree), 6)
        self.assertIn("nested/a.ftl", ripples.display(r))

    def test_attribute_only_and_variant_specificity(self):
        ref = "page = { x.title }\nother = { x.tip }\n"
        a = "x =\n    .title = { $a ->\n        [one] One\n       *[other] Many\n    }\n    .tip = Stable\n"
        r = self.pair({"x.ftl": a + ref}, {"x.ftl": a.replace("Many", "Lots") + ref})
        self.assertEqual(list(r["changes"]), ["x.title"])
        self.assertEqual([x["scope"] for x in r["changes"]["x.title"]["scopes"]], ["value/s1[other]"])
        self.assertEqual(set(r["routes"]["new"]["x.title"]), {"x.title", "page"})

    def test_disjoint_old_new_paths_no_mixed_witness(self):
        old = "-t = A\nx = { -t }\ny = static\nz = { x }\n"
        new = "-t = B\nx = static\ny = { -t }\nz = { y }\n"
        r = self.pair({"a.ftl": old}, {"a.ftl": new})
        for side, middle in (("old", "x"), ("new", "y")):
            t = r["routes"][side]["-t"]
            self.assertEqual(r["graphs"][side]["edges"][t["z"]]["to"], middle)
            self.assertEqual(set(t), {"-t", middle, "z"})

    def test_unresolved_partial_bundles_and_removal(self):
        r = self.pair({"x.ftl": "x = { -t }\n-t = Alpha\n"}, {"x.ftl": "x = { -t }\n"})
        self.assertEqual(r["changes"]["-t"]["kind"], "removed")
        self.assertNotIn("-t", r["routes"]["new"])
        self.assertIn("unresolved -t in x @ x.ftl:1:7", ripples.display(r))

    def test_nested_select_contexts_and_term_category_selector(self):
        text = """-gender = Outer
    .kind = neutral
-name = Bob
x = { -gender.kind ->
    [one] solo
   *[neutral] { $n ->
        [1] single
       *[other] { -name }
    }
    }
"""
        r = self.pair({"x.ftl": text}, {"x.ftl": text.replace("Bob", "Art").replace("single", "one only")})
        self.assertEqual(r["changes"]["x"]["scopes"][0]["scope"], "value/s1[neutral]/s1[1]")
        g = r["graphs"]["new"]
        self.assertEqual([e["scope"] for e in g["edges"] if e["to"] == "-name"], ["value/s1[neutral]/s1[other]"])
        self.assertIn("-gender.kind", [e["to"] for e in g["edges"]])

    def test_comments_formatting_and_file_move_are_ignored(self):
        r = self.pair({"x.ftl": "# note\nx = { -t }\n-t = Y\n"},
                      {"nested/y.ftl": "# new note\n\nx = {    -t    }\n-t = Y\n"})
        self.assertEqual(r["changes"], {})

    def test_argument_refs_and_string_literal_braces(self):
        old = '-term = A\nfield = Hi\nx = { FN(field) } / { -term(case: "acc") } / { "{ nope }" }\n'
        r = self.pair({}, {"x.ftl": old})
        self.assertEqual({e["to"] for e in r["graphs"]["new"]["edges"]}, {"field", "-term"})

    def test_reject_duplicate_entities_bad_syntax_bad_utf8(self):
        root = self.make("bad", {"x.ftl": "x =\n    .a = A\n", "y.ftl": "x = B\n"})
        with self.assertRaisesRegex(ripples.InputError, "duplicate x"):
            ripples.load_bundle(root)
        (root / "y.ftl").write_text("bad = {\n")
        with self.assertRaisesRegex(ripples.InputError, r"y.ftl:.*E[0-9]+"):
            ripples.load_bundle(root)
        (root / "y.ftl").write_bytes(b'\xff')
        with self.assertRaises(UnicodeError):
            ripples.load_bundle(root)

    def test_duplicate_variant(self):
        f = self.make("variants", {"x.ftl": "x = { $n ->\n    [one] Hi\n   *[one] Bye\n    }\n"})
        with self.assertRaisesRegex(ripples.InputError, "duplicate variant"):
            ripples.load_bundle(f)

    def test_round_trip_and_reproducibility(self):
        a = self.make("old", {"x.ftl": "-t = A\nx = { -t }\n"})
        b = self.make("new", {"x.ftl": "-t = B\nx = { -t }\n"})
        output = self.root / "r.json"
        cmd = [sys.executable, "-ISB", str(ROOT / "ripples.py")]
        first = subprocess.run(cmd + ["compare", str(a), str(b), "--save", str(output)], text=True,
                               capture_output=True, check=True).stdout
        self.assertTrue(output.is_file())
        (a / "x.ftl").unlink()
        (b / "x.ftl").unlink()
        again = subprocess.run(cmd + ["show", str(output)], text=True, capture_output=True, check=True).stdout
        self.assertEqual(first, again)
        payload = json.loads(output.read_text())
        payload["report"]["changes"] = {}
        output.write_text(json.dumps(payload))
        broken = subprocess.run(cmd + ["show", str(output)], text=True, capture_output=True)
        self.assertEqual(broken.returncode, 2)
        self.assertIn("checksum", broken.stderr)

    def test_example_cases(self):
        r = ripples.compare(ROOT / "examples/before", ROOT / "examples/after")
        self.assertEqual(len(r["changes"]), 6)
        self.assertEqual(set(r["routes"]["new"]["-product"]), {"-product", "navigation.label", "welcome.title", "summary"})
        self.assertEqual(set(r["routes"]["new"]["-product.category"]), {"-product.category", "category"})
        self.assertIn("summary @ dialog.ftl:3:1", ripples.display(r, message="summary"))
        self.assertEqual(r, ripples.open_report(ROOT / "evidence/demo.json"))


if __name__ == "__main__":
    unittest.main()
