"""Offline acceptance from the public CLI. Run with python3 -B verify.py."""
import csv
import json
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

    def test_unmake_has_forward_print_coordinates(self):
        # Three repeats, page 2 containing only one row.
        doc = self.sample([1, -2, 3, -2, 1], 3)
        target, _ = self.compile(doc)
        forward = read_tsv(target / "make/ledger.tsv")
        lookup = read_tsv(target / "unmake/crosswalk.tsv")
        self.assertEqual(len(lookup), 15)
        for u, cell in enumerate(lookup, 1):
            f = forward[-u]
            self.assertEqual((cell["unmake_step"], cell["make_step"], cell["make_pass"]),
                             (str(u), f["step"], f["repeat"]))
            self.assertEqual(int(cell["make_sheet"]), (int(f["step"]) - 1) // 14 + 1)
        pages = sorted((target / "unmake").glob("*.svg"))
        for page in pages:
            svg = ET.parse(page).getroot()
            for group in svg.findall(f".//{XML}g[@data-make-step]"):
                u = int(group.get("data-step"))
                f = forward[-u]
                self.assertEqual(group.get("data-make-step"), f["step"])
                self.assertEqual(group.get("data-make-pass"), f["repeat"])
            labels = [t.text for t in svg.findall(f".//{XML}text[@class='make-row']")]
            self.assertEqual(labels, ["M " + f["step"] for f in
                                      list(reversed(forward))[(int(page.stem[-4:])-1)*14:int(page.stem[-4:])*14]])
        self.assertIn("pass 3", "".join(ET.parse(pages[0]).getroot().itertext()))
        self.assertIn("pass 1", "".join(ET.parse(pages[1]).getroot().itertext()))

    def recover(self, *args, status=0):
        result = subprocess.run([sys.executable, "-B", str(ROOT / "recover.py"), *map(str, args)],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, status, result.stderr + result.stdout)
        self.assertNotIn("Traceback", result.stderr)
        return result

    def test_recover_ambiguous_and_persist_selected_checkpoint(self):
        folio, _ = self.compile(self.doc)
        result = self.recover("find", folio, "EDCBA")
        self.assertIn("2 candidate checkpoints", result.stdout)
        for step in (10, 22):
            self.assertIn(f"After make row {step} ", result.stdout)
        self.assertIn("same end order", result.stdout)
        self.assertIn("1 candidate checkpoint", self.recover(
            "find", folio, "EDCBA", "--last", "B", "A").stdout)
        self.assertNotIn("After make row 10 ", self.recover(
            "find", folio, "EDCBA", "--between", 11, 22).stdout)
        mark, card = self.work / "note.json", self.work / "note.svg"
        self.recover("mark", folio, "EDCBA", 22, mark, "--last", "B", "A")
        opened = self.recover("open", folio, mark, "--card", card)
        self.assertIn("make sheet 02, row 23", opened.stdout)
        self.assertIn("unmake sheet 01, row 7", opened.stdout)
        graphic = ET.parse(card).getroot()
        self.assertEqual(graphic.get("width"), "148mm")
        self.assertIn("B over A", "".join(graphic.itertext()))
        self.recover("open", folio, mark, "--card", card, status=2)
        self.assertIn("already exists", self.recover(
            "mark", folio, "EDCBA", 22, mark, status=2).stderr)
        wrong, _ = self.compile(self.sample([1, 1, 2, 2]))
        self.assertIn("different folio", self.recover("open", wrong, mark, status=2).stderr)
        record = json.loads(mark.read_text())
        record["order"] = list("ABCDE")
        mark.write_text(json.dumps(record))
        self.assertIn("order", self.recover("open", folio, mark, status=2).stderr)

    def test_recover_boundaries_and_pure_braid_ambiguity(self):
        dest, _ = self.compile(self.sample([1, 1]))
        result = self.recover("find", dest, "ABCDE")
        self.assertIn("2 candidate checkpoints", result.stdout)
        self.assertIn("setup", result.stdout)
        self.assertIn("finished", result.stdout)
        self.assertIn("no matching", self.recover("find", dest, "BACED", status=1).stdout)
        self.assertIn("IDs", self.recover("find", dest, "AABCE", status=2).stderr)
        self.assertIn("range", self.recover("find", dest, "ABCDE", "--between", 2, 1, status=2).stderr)
        missing = self.work / "invalid.json"
        self.recover("mark", dest, "ABCDE", 1, missing, status=2)
        self.assertFalse(missing.exists())
        seam, _ = self.compile(self.sample([1] * 15))
        handoff = self.recover("find", seam, "ABCDE", "--between", 14, 14)
        self.assertIn("make sheet 02, row 15", handoff.stdout)
        self.assertIn("unmake sheet 01, row 2", handoff.stdout)
        empty, _ = self.compile(self.sample([]))
        nothing = self.recover("find", empty, "ABCDE")
        self.assertIn("starting order", nothing.stdout)
        self.assertIn("finished", nothing.stdout)
        self.assertIn("setup", nothing.stdout)
        self.assertIn("distinct", self.recover("find", dest, "ABCDE", "--last", "A", "A",
                                               status=2).stderr)
        self.assertIn("no matching", self.recover("find", dest, "ABCDE", "--last", "C", "E",
                                                  status=1).stdout)
        ledger = dest / "make/ledger.tsv"
        ledger.write_text(ledger.read_text().replace("B A C D E", "A B C D E", 1))
        self.assertIn("disagrees at row 1", self.recover("find", dest, "ABCDE", status=2).stderr)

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
