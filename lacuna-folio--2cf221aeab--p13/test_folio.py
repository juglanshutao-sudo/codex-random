import csv
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

import folio


class EditionTests(unittest.TestCase):
    def test_source_invariant(self):
        raw = "é e\u0301\t船  é\r\n<&\n".encode()
        b = folio.new(raw)
        self.assertEqual(folio.raw_source(b), raw)
        for s in b["segments"]:
            self.assertEqual(raw[s["start"]:s["stop"]].decode(), s["text"])
        b["segments"][1]["stop"] += 1
        with self.assertRaises(ValueError):
            folio.checked(b)

    def test_invalid_index_and_breaks(self):
        for add, br in [("2,1", None), ("0", None), ("1-3", "3"), ("1-2", "3"), ("2-999", None), ("", "")]:
            with self.subTest(add=add, br=br), self.assertRaises(ValueError):
                folio.edition(folio.new(b"one two six"), "draft", None, add, "", br)

    def test_e2e(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            def cli(*args, ok=True):
                result = subprocess.run([sys.executable, str(Path(folio.__file__).resolve()), *args],
                                        cwd=d, capture_output=True)
                self.assertEqual(result.returncode == 0, ok, (args, result.stderr))
                return result.stdout

            raw = ("Ferry secret\r\n" * 18 + "<sea> Ferry").encode()
            (d/"s").write_bytes(raw)
            cli("init", "s", "book")
            cli("edit", "book", "Wind", "a", "--add", "1,37-38", "--break-after", "1")
            cli("edit", "a", "Land", "b", "--from-edition", "Wind", "--drop", "1", "--add", "3")
            self.assertEqual(cli("poem", "b", "Land"), b"Ferry <sea> Ferry\n")
            rows = list(csv.DictReader(io.StringIO(cli("collate", "b").decode())))
            self.assertEqual([r["id"] for r in rows if r["Wind"] != r["Land"]], ["1","3"])
            cli("print", "b", "Wind", "out")
            pages = sorted((d/"out").glob("*.svg"))
            self.assertEqual(len(pages), 2)
            for p in pages:
                tree = ET.parse(p)
                self.assertEqual(tree.getroot().get("height"), "297mm")
                self.assertNotIn(b"secret", p.read_bytes())
            self.assertIn("<sea>", list(ET.parse(pages[-1]).getroot().itertext()))
            cli("print", "b", "Wind", "out", ok=False)
            cli("restore", "b", "restored")
            self.assertEqual((d/"restored").read_bytes(), raw)
            cli("init", "s", "b", ok=False)
            data = json.loads((d/"b").read_text())
            data["sha256"] = "0" * 64
            (d/"bad").write_text(json.dumps(data))
            cli("restore", "bad", "extra", ok=False)
            self.assertFalse((d/"extra").exists())

    def test_outer_spaces(self):
        for name in ["Draft ", " Draft"]:
            with self.assertRaises(ValueError):
                folio.edition(folio.new(b"pen"), name, None, "1", "", None)
            b = folio.new(b"pen")
            b["editions"][name] = {"keep": [1], "breaks": []}
            with self.assertRaises(ValueError):
                folio.checked(b)
        folio.edition(folio.new(b"pen"), "Echo West", None, "1", "", None)

    def test_large_folio_order(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p / "source").write_bytes(b"word\n" * 16001)
            folio.run(["init", str(p/"source"), str(p/"book")])
            folio.run(["edit", str(p/"book"), "East", str(p/"edition"), "--add", "1"])
            folio.run(["print", str(p/"edition"), "East", str(p/"plates")])
            pages = sorted((p/"plates").glob("*.svg"))
            self.assertEqual(len(pages), 1001)
            for i, page in enumerate(pages, 1):
                self.assertEqual(list(ET.parse(page).getroot().itertext())[-1], f"{i} / 1001")

    def test_apparatus_replays_variants(self):
        b = folio.new("é é A&B tide sea".encode())
        folio.edition(b, "A", None, "1-2,4-5", "", "2")
        folio.edition(b, "B", None, "2-5", "", "4")
        tree = ET.fromstring(folio.apparatus(b, "A", "B"))
        ns = {"t": "http://www.tei-c.org/ns/1.0"}
        apps = tree.findall(".//t:app", ns)
        self.assertEqual([(a.get("n"), a.get("loc")) for a in apps], [("1-4","utf8:0-14")])
        kept = set(b["editions"]["A"]["keep"])
        ends = set(b["editions"]["A"]["breaks"])
        for app in apps:
            lo, hi = map(int, app.get("n").split("-"))
            kept.difference_update(range(lo, hi+1))
            ends.difference_update(range(lo, hi+1))
            last = None
            for node in app.find("t:rdg", ns):
                if node.tag.endswith("}w"):
                    last = int(node.get("n"))
                    self.assertEqual(node.text, folio.words(b)[last-1]["text"])
                    kept.add(last)
                else:
                    self.assertEqual(node.tag, "{http://www.tei-c.org/ns/1.0}lb")
                    ends.add(last)
        self.assertEqual(sorted(kept), b["editions"]["B"]["keep"])
        self.assertEqual(sorted(ends), b["editions"]["B"]["breaks"])

    def test_published_examples(self):
        b = folio.load("examples/folio.json")
        self.assertEqual(folio.raw_source(b), Path("examples/source.txt").read_bytes())
        self.assertEqual(folio.poem(b, "Tide table"), Path("evidence/tide.txt").read_text())
        self.assertEqual(folio.collate(b).encode(), Path("evidence/concordance.csv").read_bytes())
        self.assertEqual(folio.apparatus(b, "Tide table", "Paper watch"), Path("evidence/apparatus.xml").read_bytes())
        self.assertEqual(list(folio.plates(b, "Paper watch")), [("plate-001.svg", Path("evidence/paper/plate-001.svg").read_bytes())])
        self.assertEqual(list(folio.plates(b, "Tide table")), [("plate-001.svg", Path("evidence/tide/plate-001.svg").read_bytes())])


if __name__ == "__main__":
    unittest.main(verbosity=2)
