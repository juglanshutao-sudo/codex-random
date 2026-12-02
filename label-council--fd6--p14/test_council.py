import csv
import json
import math
from pathlib import Path
import tempfile
import unittest

import council
from evaluate import generate, SEEDS, REGIMES

ROOT = Path(__file__).parent


class Adjudication(unittest.TestCase):
    def test_hand_posterior_explanation(self):
        data = council.prepare([("x", "a", "A"), ("x", "b", "B")], classes=["A", "B", "C"])
        # Prior × P(a=A|k) × P(b=B|k) = .5*.8*.1, .3*.2*.8, .2*.1*.2
        expected = [.04 / .092, .048 / .092, .004 / .092]
        model = {"prior": [.5, .3, .2], "posterior": {"x": expected}, "confusion": {
            "a": [[.8, .1, .1], [.2, .6, .2], [.1, .2, .7]],
            "b": [[.8, .1, .1], [.1, .8, .1], [.1, .2, .7]]}}
        e = council.explain(data, model, "x")
        for got, wanted in zip(e["vote_only_posterior_under_fitted_parameters"].values(), expected):
            self.assertAlmostEqual(got, wanted)
        self.assertAlmostEqual(e["prior_log_odds"] + sum(e["worker_log_odds"].values()), math.log(1.2))

    def test_single_m_step_exact_counts(self):
        data = council.prepare([("i", "w", "B"), ("j", "w", "A")], [("i", "A"), ("j", "A")], ["A", "B", "C"])
        m = council.fit(data)
        self.assertEqual(m["prior"], [.6, .2, .2])
        self.assertEqual(m["confusion"]["w"][0], [.4, .4, .2])
        self.assertEqual(m["confusion"]["w"][1], [1 / 3] * 3)
        self.assertEqual(m["posterior"]["i"], [1, 0, 0])

    def test_em_sparse_components_objective(self):
        data = council.prepare([("a", "r", "x"), ("b", "s", "y")], [("a", "x")], ["x", "y", "z"])
        m = council.fit(data, smoothing=1e-9)
        self.assertEqual(len(council.components(data)), 2)
        self.assertEqual(council.components(data)[1]["anchor_counts"], {})
        for dist in [m["prior"], *m["posterior"].values(), *m["confusion"]["r"], *m["confusion"]["s"]]:
            self.assertAlmostEqual(sum(dist), 1)
            self.assertTrue(all(math.isfinite(x) for x in dist))
        self.assertTrue(all(b >= a - 1e-9 for a, b in zip(m["objective"], m["objective"][1:])))

    def test_duplicates_and_bad_anchors(self):
        sample = [("i", "w", "A"), ("j", "w", "B")]
        for extra in [("i", "w", "A"), ("i", "w", "B")]:
            with self.assertRaises(ValueError):
                council.prepare(sample + [extra])
        for anchors in [[("missing", "A")], [("i", "B"), ("i", "A")]]:
            with self.assertRaises(ValueError):
                council.prepare(sample, anchors)
        with self.assertRaises(ValueError):
            council.prepare(sample, classes=["A", "C"])

    def test_disjoint_stratified_oracle(self):
        for regime in REGIMES:
            for seed in SEEDS:
                votes, anchors, gold = generate(regime, seed)
                self.assertEqual(len(gold), 138)
                self.assertEqual(len(anchors), 12)
                self.assertFalse(set(gold) & set(dict(anchors)))
                self.assertEqual(set(gold) | set(dict(anchors)), {i for i, w, l in votes})

    def test_decision_tie_and_nonconvergence(self):
        data = council.prepare([("i", "alice", "a"), ("i", "bob", "b")])
        m = council.fit(data)
        self.assertEqual(council.review_rows(data, m)[0]["margin"], 0)
        self.assertTrue(council.explain(data, m, "i")["near_tie"])
        votes, anchors, gold = generate("adversarial", 17)
        self.assertFalse(council.fit(council.prepare(votes, anchors), limit=1)["converged"])

    def test_cli_review_reload_export(self):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp)
            base, reviewed, export = [str(p / f) for f in ["base.json", "review.json", "out.csv"]]
            council.main(["fit", str(ROOT / "demo/votes.csv"), base, "--anchors", str(ROOT / "demo/anchors.csv")])
            before = Path(base).read_bytes()
            self.assertEqual(council.main(["explain", base, "A12"])["comparison"][0], "letter")
            council.main(["bind", base, "A12", "brief", reviewed, "--reason", "case register"])
            self.assertEqual(council.main(["explain", reviewed, "A12"])["posterior"]["brief"], 1)
            self.assertEqual(council.main(["history", reviewed])["corrections"][0]["reason"], "case register")
            queue = council.main(["queue", reviewed])
            self.assertNotIn("A12", [r["item"] for r in queue])
            self.assertEqual([r["margin"] for r in queue], sorted(r["margin"] for r in queue))
            council.main(["export", reviewed, export])
            with open(export) as f:
                result = {r["item"]: r for r in csv.DictReader(f)}
            self.assertEqual(len(result), 16)
            self.assertEqual(float(result["A12"]["p:brief"]), 1)
            with self.assertRaises(FileExistsError):
                council.main(["export", reviewed, export])
            self.assertEqual(Path(base).read_bytes(), before)
            tampered = json.loads(before)
            tampered["payload"]["data"]["anchors"].clear()
            Path(base).write_text(json.dumps(tampered))
            with self.assertRaisesRegex(ValueError, "checksum"):
                council.load(base)


if __name__ == "__main__":
    unittest.main()
