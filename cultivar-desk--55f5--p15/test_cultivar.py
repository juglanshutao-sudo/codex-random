import argparse
from contextlib import closing
import csv
import io
import json
import math
from pathlib import Path
import sqlite3
import tempfile
import unittest

import numpy as np
from sklearn.datasets import load_wine

from cultivar import connect, get_model, run
from wine_model import prediction, probabilities

FIXTURE = Path(__file__).parent / "examples/inbox.csv"

class DeskTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.db = self.root / "desk.sqlite"
        self.call("train", seed=17, alpha=0.1)
        with closing(connect(self.db)) as db:
            self.model_id, self.model, self.report = get_model(db)

    def call(self, cmd, **kwargs):
        return run(argparse.Namespace(cmd=cmd, db=self.db, **kwargs))

    def test_disjoint_scale_and_reference_pool(self):
        d = load_wine()
        splits = self.model["splits_zero_based"]
        all_ids = sum(splits.values(), [])
        self.assertEqual(sorted(all_ids), list(range(len(d.data))))
        np.testing.assert_allclose(self.model["mean"], d.data[splits["train"]].mean(axis=0))
        self.assertEqual(sorted(r["row"] for r in self.model["reference_rows"]), sorted(splits["train"]))
        self.assertEqual(set(r["row"] for r in self.report["test_rows"]), set(splits["test"]))

    def test_independent_quantile_oracle_and_metrics(self):
        d = load_wine()
        cal = self.model["splits_zero_based"]["calibration"]
        cutoffs = {}
        for k, label in enumerate(self.model["labels"]):
            scores = []
            for i in cal:
                if d.target[i] == k:
                    _, p = probabilities(self.model, d.data[i])
                    scores.append(1 - p[k])
            rank = math.ceil((len(scores) + 1) * 0.9)
            cutoffs[label] = sorted(scores)[rank - 1] if rank <= len(scores) else math.inf
        for row in self.report["test_rows"]:
            expected = [label for label in self.model["labels"] if 1 - row["probabilities"][label] <= cutoffs[label]]
            self.assertEqual(row["set"], expected)
        truth = [r["true_label"] in r["set"] for r in self.report["test_rows"]]
        self.assertEqual(sum(truth), self.report["overall"]["covered"])
        self.model["alpha"] = 0.001
        self.assertEqual(prediction(self.model, d.data[0])["width"], 3)

    def test_queue_orders_and_reopens_actual_decisions(self):
        batch = self.call("predict", csv=FIXTURE, source="UCI queue fixture")
        def queue(resolved=False):
            return json.loads(self.call("queue", batch=batch, include_resolved=resolved))["queue"]
        self.assertEqual(queue()[0]["sample_id"], "wine-162")
        self.assertIn("empty-set", queue()[0]["reasons"])
        self.call("review", batch=batch, sample="wine-162", decision="defer", reviewer="demo", note="check source")
        self.assertIn("deferred", queue()[0]["reasons"])
        self.call("review", batch=batch, sample="wine-162", decision="class_2", reviewer="demo", note="source confirmed")
        self.assertNotIn("wine-162", [r["sample_id"] for r in queue()])
        self.assertEqual(queue(True)[0]["decision"], "class_2")

    def test_frozen_import_review_export(self):
        args = dict(csv=FIXTURE, source="UCI replay")
        batch = self.call("predict", **args)
        self.assertEqual(batch, self.call("predict", **args))
        self.assertEqual(len(json.loads(self.call("batches"))), 1)
        initial = json.loads(self.call("show", batch=batch, sample="wine-162"))["samples"][0]
        self.assertEqual(initial["decision"], "unreviewed")
        review = dict(batch=batch, sample="wine-162", reviewer="Reviewer A", note="Revealed label after query")
        self.call("review", **review, decision="defer")
        self.call("review", **review, decision="class_2")
        out = self.root / "archive.json"
        self.call("export", batch=batch, out=out)
        saved = json.loads(out.read_text())
        record = saved["samples"][-1]
        self.assertEqual(record["prediction"], initial["prediction"])
        self.assertEqual(record["decision"], "class_2")
        self.assertEqual([d["decision"] for d in record["history"]], ["defer", "class_2"])
        self.assertEqual(saved["batch"]["model_id"], self.model_id)
        with self.assertRaisesRegex(ValueError, "already exists"):
            self.call("export", batch=batch, out=out)

    def test_bad_csv_atomic_and_order_independent(self):
        rows = list(csv.reader(io.StringIO(FIXTURE.read_text())))
        path = self.root / "in.csv"
        def write(lines):
            with path.open("w", newline="") as f:
                csv.writer(f).writerows(lines)
        for invalid in [rows[1], rows[1][:-1], [*rows[2][:-1], "nan"], [*rows[2][:-1], "oops"]]:
            write([rows[0], rows[1], invalid])
            with self.assertRaises(ValueError):
                self.call("predict", csv=path, source="fixture")
            self.assertEqual(json.loads(self.call("batches")), [])
        write([r[::-1] for r in rows])
        batch = self.call("predict", csv=path, source="fixture")
        first = json.loads(self.call("show", batch=batch, sample="wine-15"))["samples"][0]
        self.assertEqual(first["measurements"]["alcohol"], float(rows[1][1]))

if __name__ == "__main__":
    unittest.main()
