from pathlib import Path
import random
import unittest

from benchmark import rank_scan
from lexicon import Model, train
from merge_lexicon import audit


class RankedReplayTests(unittest.TestCase):
    def test_heap_vs_full_replay(self):
        rng = random.Random(77)
        for _ in range(20):
            corpus = [bytes(rng.choice(b"abct#a ") for _ in range(56)) for _ in range(4)]
            model = train(corpus, 18, 1)
            for word in corpus + [b"a"*63, bytes(range(256)), rng.randbytes(300)]:
                self.assertEqual(model.encode(word), rank_scan(model, word))

    def test_uniform_even_and_odd_remainders(self):
        model = train([b"a"*53, b"a"*79, b"a"*137, b"a"*1024], 30, 1)
        for size in [*range(1, 176), 1024, 2047, 4096]:
            data = b"a" * size
            self.assertEqual(model.encode(data), rank_scan(model, data))

    def test_curve_matches_training_prefix_models(self):
        root = Path(__file__).resolve().parent/"examples"
        model = train([(root/"train.txt").read_bytes()], 64)
        path = root/"heldout.jsonl"
        report = audit(model, path, curve=True)
        for point in report["prefix_curve"]:
            prefix = Model(model.rules[:point["merges"]])
            self.assertEqual(point["heldout_tokens"], audit(prefix, path)["learned_tokens"])
        self.assertEqual(sum(p["heldout_replacements"] for p in report["prefix_curve"]),
                         report["byte_baseline"] - report["learned_tokens"])
