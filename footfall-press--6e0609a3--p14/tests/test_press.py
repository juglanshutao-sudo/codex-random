from collections import Counter
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from itertools import product
import json
from math import prod
from pathlib import Path
import random
import tempfile
import unittest

from inside import LineChart
from learning import fit
from manuscript import read
from press import main, verify
from stanza import Stanza, compose
from test_inside import ROOT, enumerate_symbol, oracle

TOY = ROOT / "examples/tickets.json"
LOCK = ROOT / "examples/lock.json"


def command(*args):
    out, err = StringIO(), StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main([str(a) for a in args])
    return code, out.getvalue(), err.getvalue()


class DistributionTests(unittest.TestCase):
    def test_stanza_all_tickets_against_unconstrained_cartesian_product(self):
        s = read(TOY)
        s["form"] = {"scheme": "ABA", "lines": [{"root": "note", "meter": "1"}] * 3}
        s["lexicon"]["note"] = [
            {"text": w, "weight": k, "stress": "1", "rhyme": f}
            for w, k, f in [("stay", 2, "ay"), ("day", 1, "ay"), ("shine", 2, "ine"), ("sea", 1, "ee")]
        ]
        chart = Stanza(s)
        reference = Counter()
        derivations = list(enumerate_symbol(s, "note"))
        for three in product(derivations, repeat=3):
            ids = tuple(t[0][0][1] for t in three)
            a, b, c = [s["lexicon"]["note"][i]["rhyme"] for i in ids]
            if a == c and a != b:
                reference[ids] += prod(t[1] for t in three)
        self.assertEqual(chart.mass, sum(reference.values()))
        drawn = Counter()
        for rank in range(chart.mass):
            lines = chart.unrank(rank)["lines"]
            drawn[tuple(line["words"][0]["entry"] for line in lines)] += 1
        self.assertEqual(drawn, reference)

    def test_random_acyclic_inputs_vs_brute_force(self):
        rng = random.Random(336)
        for i in range(40):
            s = read(TOY)
            for name in ("pickup", "note", "long"):
                s["lexicon"][name] = [
                    {"text": str(j), "stress": rng.choice(["0", "1", "01", "10"]),
                     "rhyme": rng.choice(["ay", "oy"]), "weight": rng.randint(1, 4)} for j in range(3)
                ]
            s["grammar"]["mid"] = [{"symbols": ["pickup", "long"], "weight": 2},
                                   {"symbols": ["note"], "weight": 3}]
            s["grammar"]["line"] = [{"symbols": ["mid", "mid"], "weight": 2},
                                    {"symbols": ["long"], "weight": 1}]
            meter = rng.choice(["1", "01", "110", "1010", "0101", "00110"])
            chart = LineChart(s, "line", meter)
            for fam in ("ay", "oy"):
                self.assertEqual(chart.total(fam), sum(oracle(s, "line", meter, fam).values()), i)

    def test_three_impossibility_explanations(self):
        base = read(ROOT / "examples/impossible.json")
        self.assertIn("2 distinct", Stanza(base).reason())
        base["form"]["scheme"] = "AA"
        base["form"]["lines"][1] = {"root": "note", "meter": "1"}
        base["lexicon"]["note"] = [base["lexicon"]["note"][1]]
        self.assertIn("no common", Stanza(base).reason())
        base["form"]["lines"][0]["meter"] = "111"
        self.assertIn("line 1", Stanza(base).reason())


class AuthorTests(unittest.TestCase):
    def test_edited_pronunciation_and_cycle(self):
        s = read(TOY)
        s["lexicon"]["long"][1]["stress"] = "01"
        self.assertEqual(LineChart(s, "line", "01").total("ime"), 30)
        s["grammar"]["ending"][0]["symbols"] = ["line"]
        with self.assertRaisesRegex(ValueError, "cycle"):
            Stanza(s)

    def test_replay_scan_and_export_at_cli(self):
        with tempfile.TemporaryDirectory() as d:
            edition, book = Path(d)/"edition.json", Path(d)/"book.md"
            args = ("compose", LOCK, "--seed", "sill-12", "--count", "3", "--out", edition)
            self.assertEqual(command(*args)[0], 0)
            before = edition.read_bytes()
            self.assertEqual(command(*args)[0], 0)
            self.assertEqual(before, edition.read_bytes())
            self.assertIn("12 lines", command("verify", LOCK, edition)[1])
            self.assertEqual(command("render", LOCK, edition, "--out", book)[0], 0)
            self.assertIn("Beside the bridge the eddies play", book.read_text())
            e = read(edition)
            e["poems"][0]["lines"][0]["words"][0]["entry"] += 1
            edition.write_text(json.dumps(e))
            self.assertIn("differs", command("verify", LOCK, edition)[2])
            self.assertEqual(command("render", LOCK, edition, "--out", book)[0], 2)
            self.assertEqual(command("compose", ROOT/"examples/impossible.json", "--seed", "s", "--out", book)[0], 2)
            self.assertIn("Beside the bridge", book.read_text())

    def test_corpus_fit_scores_and_split_isolation(self):
        s = read(LOCK)
        c = read(ROOT / "examples/pilot-corpus.json")
        fitted, metrics = fit(s, c)
        self.assertEqual([e["posterior"] for e in metrics["entries"]], [3, 9, 2])
        loss = metrics["heldout_nats_per_choice"]
        self.assertLess(loss["after"], loss["before"])
        other_holdout = dict(c, holdout=["The keeper listens."])
        self.assertEqual(fitted, fit(s, other_holdout)[0])
        changed_loss = fit(s, other_holdout)[1]["heldout_nats_per_choice"]
        self.assertGreater(changed_loss["after"], changed_loss["before"])
        changed = dict(c, holdout=[c["train"][0]])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            fit(s, changed)
        tuned = Stanza(fitted)
        self.assertEqual(verify(tuned, compose(tuned, "pilot", 2)), 8)
        with self.assertRaisesRegex(ValueError, "fingerprint"):
            verify(Stanza(s), compose(tuned, "pilot", 1))

    def test_invalid_manuscripts(self):
        for key, value in [("weight", True), ("stress", []), ("rhyme", 12), ("text", "a\nb")]:
            bad = read(TOY)
            bad["lexicon"]["pickup"][0][key] = value
            with self.assertRaises(ValueError):
                Stanza(bad)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"dup.json"
            p.write_text('{"title":"one","title":"two"}')
            self.assertIn("duplicate", command("inspect", p)[2])

    def test_diversity_and_scansion_over_many_seeds(self):
        stanza = Stanza(read(LOCK))
        texts = set()
        for seed in range(100):
            edition = compose(stanza, str(seed), 1)
            self.assertEqual(verify(stanza, edition), 4)
            texts.update(line["text"] for line in edition["poems"][0]["lines"])
        self.assertGreater(len(texts), 160)


if __name__ == "__main__":
    unittest.main()
