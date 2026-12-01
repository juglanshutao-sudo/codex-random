import itertools
import json
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

from reed import Decoder, apply, boundaries, evaluate, read_model, save, train

ROOT = Path(__file__).resolve().parents[1]


class LatticeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        self.corpus = self.dir / "corpus"
        self.corpus.write_text("a aa aaa aa b a b ab")
        self.model = train(self.corpus)
        self.decoder = Decoder(self.model)

    def test_every_cut_oracle(self):
        counts = {"a": 2, "aa": 2, "aaa": 1, "b": 2, "ab": 1}
        for text in ["aaaaab", "baax", "aaabax", "🍋ba", "x"]:
            weights = {}
            for mask in itertools.product((False, True), repeat=len(text)-1):
                cuts = [0] + [i for i, cut in enumerate(mask, 1) if cut] + [len(text)]
                words = tuple(text[l:r] for l, r in zip(cuts, cuts[1:]))
                if all(w in counts or len(w) == 1 for w in words):
                    weight = Fraction(1)
                    for w in words:
                        weight *= Fraction(counts.get(w, 1), 9)
                    weights[words] = weight
            for k in (1, 3, 100):
                report = self.decoder.inspect(text, k)
                paths = report["paths"]
                actual = [tuple(t["token"] for t in p["tokens"]) for p in paths]
                self.assertEqual(len(set(actual)), len(actual))
                self.assertEqual([weights[a] for a in actual], sorted(weights.values(), reverse=True)[:k])
                total = sum(weights.values())
                for p, words in zip(paths, actual):
                    self.assertAlmostEqual(p["model_share"], float(weights[words]/total))
                    self.assertAlmostEqual(p["score"], sum(t["log_weight"] for t in p["tokens"]))
                    for edge in p["tokens"]:
                        self.assertEqual(text[edge["start"]:edge["end"]], edge["token"])
                expected_tail = 1 - sum(weights[a] for a in actual)/total
                self.assertAlmostEqual(report["unlisted_model_share"], float(expected_tail))

    def test_unknown_and_unicode(self):
        d = self.decoder.inspect("🍋a", 5)
        self.assertEqual([e["kind"] for e in d["paths"][0]["tokens"]], ["unknown-char", "lexical"])
        self.assertEqual(len(d["paths"]), 1)
        self.assertAlmostEqual(d["paths"][0]["model_share"], 1)
        self.assertEqual(self.decoder.inspect("x"*1400, 1)["paths"][0]["tokens"][-1]["end"], 1400)

    def test_invalid_inputs(self):
        for text, k in (("", 1), ("x x", 1), ("x", 0), ("x", 101)):
            with self.assertRaises(ValueError):
                self.decoder.inspect(text, k)
        self.corpus.write_text("\n")
        with self.assertRaises(ValueError):
            train(self.corpus)
        p = self.dir / "bad"
        p.write_text('{"format":"reed-unigram-1","base_counts":{"a":true}}')
        with self.assertRaises(ValueError):
            read_model(p)

    def test_metrics_by_hand(self):
        p = self.dir / "gold"
        p.write_text("aa x\nxq\n")
        data = evaluate(self.decoder, p, 2)
        self.assertEqual(boundaries(["ab", "c", "def"]), {2,3})
        for method in data["metrics"].values():
            self.assertEqual((method["tp"], method["fp"], method["fn"]), (1,1,0))
            self.assertAlmostEqual(method["boundary_f1"], 2/3)
        p.write_text("x\n")
        self.assertIsNone(evaluate(self.decoder, p, 1)["metrics"]["unigram"]["boundary_f1"])

    def test_corrections_are_replayable_and_idempotent(self):
        model = train(ROOT / "data/workshop.txt")
        event = {"id":"example-1", "text":"sealamp", "tokens":["sea","lamp"], "copies":1}
        before = Decoder(model).inspect("sealamp", 1)["paths"][0]["tokens"]
        self.assertEqual([t["token"] for t in before], ["seal","amp"])
        new = apply(model, event)
        after = Decoder(new).inspect("sealamp", 1)["paths"][0]["tokens"]
        self.assertEqual([t["token"] for t in after], ["sea","lamp"])
        self.assertEqual(apply(new, event), new)
        for override in ({"text":"seelamp"}, {"copies":0}, {"id":""}, {"tokens":["seal","amp"]}):
            with self.assertRaises(ValueError):
                apply(new, dict(event, **override))
        p = self.dir / "model"
        save(p, new)
        save(p, new)
        self.assertEqual(train(ROOT / "data/workshop.txt", p), new)
        with self.assertRaises(ValueError):
            train(self.corpus, p)
        with self.assertRaises(ValueError):
            save(p, model)
        self.assertEqual(read_model(p), new)

    def test_evaluation_identifies_model_even_when_predictions_match(self):
        gold = self.dir / "gold"
        gold.write_text("seal")
        base = train(ROOT / "data/workshop.txt")
        event = {"id":"example-1", "text":"sealamp", "tokens":["sea","lamp"], "copies":1}
        edited = apply(base, event)
        target = self.dir / "saved"
        save(target, edited)
        replay = train(ROOT / "data/workshop.txt", target)
        reports = [evaluate(Decoder(m), gold, 1) for m in (base, edited, replay)]
        self.assertEqual(reports[0]["metrics"], reports[1]["metrics"])
        self.assertNotEqual(reports[0]["model"]["sha256"], reports[1]["model"]["sha256"])
        self.assertEqual(reports[1], reports[2])
        self.assertEqual(reports[1]["model"]["corrections"], 1)
        self.assertEqual(reports[0]["model"]["base_corpus_sha256"], base["corpus_sha256"])

    def test_cli(self):
        p = self.dir / "model"
        cli = [sys.executable, str(ROOT/"reed.py")]
        subprocess.run([*cli,"train",str(self.corpus),"--out",str(p)], check=True, capture_output=True)
        got = subprocess.run([*cli,"inspect",str(p),"aax","--json"], check=True, capture_output=True)
        self.assertEqual(json.loads(got.stdout)["text"], "aax")
        bad = subprocess.run([*cli,"correct",str(p),"aax","aa y","--id","q","--out",str(self.dir/"next")],
                             capture_output=True)
        self.assertEqual(bad.returncode, 2)
        self.assertFalse((self.dir/"next").exists())


if __name__ == "__main__":
    unittest.main()
