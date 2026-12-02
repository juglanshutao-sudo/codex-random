"""Offline acceptance from the public CLI. Run with python3 -B verify.py."""
import csv
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent
CLI = ROOT / "knotfolio.py"
XML = "{http://www.w3.org/2000/svg}"
DEMO = ROOT / "examples" / "undertow.json"


def read_tsv(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def inverse_letters(word):
    return [-i for i in reversed(word)]


def tighten(word):
    reduced = []
    for letter in word:
        if reduced and reduced[-1] == -letter:
            reduced.pop()
        else:
            reduced.append(letter)
    return reduced


def action_from_trace(rows, labels):
    """Artin free-group substitution from independently observed over/under IDs."""
    images = [[i + 1] for i in range(len(labels))]
    lanes = list(labels)
    for row in rows:
        over, under = row["over"], row["under"]
        p, q = lanes.index(over), lanes.index(under)
        assert abs(p - q) == 1
        i = min(p, q)
        a, b = images[i:i + 2]
        if p < q:
            images[i:i + 2] = [tighten(a + b + inverse_letters(a)), a]
        else:
            images[i:i + 2] = [b, tighten(inverse_letters(b) + a + b)]
        lanes[p], lanes[q] = lanes[q], lanes[p]
        assert row["order"].split() == lanes
    return images


class WorkshopTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.work = Path(self.temp.name)
        self.doc = json.loads(DEMO.read_text())
        self.i = 0

    def compile(self, doc, good=True):
        self.i += 1
        source = self.work / f"score-{self.i}.json"
        target = self.work / f"folio-{self.i}"
        source.write_text(json.dumps(doc))
        p = subprocess.run([sys.executable, "-B", str(CLI), str(source), str(target)],
                           capture_output=True, text=True)
        if good:
            self.assertEqual(p.returncode, 0, p.stderr)
        else:
            self.assertNotEqual(p.returncode, 0)
            self.assertFalse(target.exists())
            self.assertNotIn("Traceback", p.stderr)
        return target, p

    def sample(self, word, repeat=1):
        return dict(title="Test score", threads=self.doc["threads"],
                    sections=[dict(name="Trial", word=word, repeat=repeat)])

    def test_craft_source_and_per_cord_trace(self):
        doc = json.loads((ROOT / "evidence/inputs/potter-pass.json").read_text())
        dest, _ = self.compile(doc)
        rows = read_tsv(dest / "make/ledger.tsv")
        self.assertEqual([(r["over"], r["under"]) for r in rows],
                         [("E", "D"), ("C", "E"), ("A", "B"), ("E", "A")])
        per = read_tsv(dest / "make/threads.tsv")
        self.assertEqual([(r["step"], r["from"], r["to"], r["role"]) for r in per
                          if r["thread"] == "E"],
                         [("1", "5", "4", "over"), ("2", "4", "3", "under"),
                          ("4", "3", "2", "over")])
        self.assertEqual(rows[-1]["order"], "B E A C D")

    def test_relations_and_nontrivial_pure_braid(self):
        def observed(word):
            target, _ = self.compile(self.sample(word))
            return action_from_trace(read_tsv(target / "make/ledger.tsv"), "ABCDE")
        self.assertEqual(observed([1, 2, 1]), observed([2, 1, 2]))
        self.assertEqual(observed([1, -3]), observed([-3, 1]))
        self.assertEqual(observed([-2, 2]), observed([]))
        self.assertNotEqual(observed([2, 2]), observed([]))

    def test_inverse_replay_and_long_page_handoffs(self):
        rng = random.Random(625)
        word = [rng.choice([1, 2, 3, 4, -1, -2, -3, -4]) for _ in range(173)]
        doc = self.sample(word, 6)
        doc["start"] = list("DACEB")
        target, _ = self.compile(doc)
        forward = read_tsv(target / "make/ledger.tsv")
        backward = read_tsv(target / "unmake/ledger.tsv")
        self.assertEqual(len(forward), 1038)
        self.assertEqual(forward[-1]["order"].split(),
                         json.loads((target / "inverse.json").read_text())["start"])
        self.assertEqual(backward[-1]["order"], "D A C E B")
        for f, b in zip(forward, reversed(backward)):
            self.assertEqual((f["over"], f["under"], int(f["generator"])),
                             (b["over"], b["under"], -int(b["generator"])))
        for direction, initial in [("make", list("DACEB")), ("unmake", forward[-1]["order"].split())]:
            pages = sorted((target / direction).glob("*.svg"))
            self.assertEqual(len(pages), 75)
            incoming = initial
            for i, page in enumerate(pages):
                svg = ET.parse(page).getroot()
                row = (forward if direction == "make" else backward)[min((i+1)*14,1038)-1]
                self.assertEqual(svg.get("data-in").split(), incoming)
                self.assertEqual(svg.get("data-out"), row["order"])
                self.assertEqual([t.text for t in svg.findall(f".//{XML}text[@class='in-id']")], incoming)
                incoming = row["order"].split()
                self.assertEqual([t.text for t in svg.findall(f".//{XML}text[@class='out-id']")], incoming)

    def test_inverse_can_be_reopened_and_compiled(self):
        dest, _ = self.compile(self.doc)
        dest2, _ = self.compile(json.loads((dest / "inverse.json").read_text()))
        self.assertEqual((dest / "unmake/ledger.tsv").read_bytes(),
                         (dest2 / "make/ledger.tsv").read_bytes())

    def test_empty_and_repeated_color(self):
        doc = self.sample([])
        doc["threads"][0]["ink"] = doc["threads"][1]["ink"]
        dest, _ = self.compile(doc)
        self.assertEqual(len(read_tsv(dest / "make/ledger.tsv")), 0)
        svg = ET.parse(next((dest / "make").glob("*.svg"))).getroot()
        self.assertEqual(svg.get("data-in"), svg.get("data-out"))
        self.assertIn("No crossings", "".join(svg.itertext()))

    def test_validation_and_output_preservation(self):
        for bad, message in [
            (self.sample([0]), "word"), (self.sample([5]), "word"),
            (self.sample([True]), "word"), (self.sample([1], 0), "repeat"),
            (self.sample([1], 20001), "crossings"),
            (dict(self.sample([1]), expect_end=list("ABCDE")), "expected"),
            (dict(self.sample([1]), start=list("AABCD")), "start"),
            (dict(self.sample([1]), unfamiliar=True), "unfamiliar")
        ]:
            with self.subTest(message=message):
                _, run = self.compile(bad, False)
                self.assertIn(message, run.stderr)
        target, _ = self.compile(self.doc)
        sentinel = target / "user-note"
        sentinel.write_text("keep")
        p = subprocess.run([sys.executable, "-B", str(CLI), str(DEMO), str(target)],
                           capture_output=True, text=True)
        self.assertNotEqual(p.returncode, 0)
        self.assertEqual(sentinel.read_text(), "keep")


if __name__ == "__main__":
    unittest.main(verbosity=2)
