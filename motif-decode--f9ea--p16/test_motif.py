import csv
import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from motif import features, fit, predict, read_data, validate_model
from phase import roll

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data/samples.csv"


class RhythmTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = read_data(DATA)
        cls.model = fit(cls.rows)

    def test_time_scaling(self):
        for r in self.rows:
            v = r["intervals_ms"]
            original = predict(self.model, v)
            for factor in (0.03125, 7.4, 80):
                scaled = predict(self.model, [x*factor for x in v])
                self.assertEqual(scaled["prediction"], original["prediction"])
                self.assertAlmostEqual(scaled["distance"], original["distance"], places=11)

    def test_retraining_changes_classes(self):
        relabeled = [row | {"label": "three" if row["label"]=="skip" else row["label"]} for row in self.rows]
        model = fit(relabeled)
        self.assertEqual("three", predict(model, [600,400,200]*2)["prediction"])
        self.assertNotIn("skip", model["classes"])

    def test_unseen_groups_never_fit(self):
        fit_only = fit([r for r in self.rows if r["split"]=="train"])
        self.assertEqual(fit_only, self.model)
        seen = {e['group'] for c in fit_only['classes'].values() for e in c['examples']}
        self.assertFalse(any(r["group"] in seen for r in self.rows if r["split"]=="test"))

    def test_duplicate_tempo_performance_keeps_group_weight(self):
        train = next(r for r in self.rows if r["split"]=="train")
        copied = self.rows + [train | {"id": f"copy-{i}"} for i in range(100)]
        model = fit(copied)
        for a,b in zip(self.model["classes"][train["label"]]["center"], model["classes"][train["label"]]["center"]):
            self.assertAlmostEqual(a, b, places=6)

    def test_saved_example_is_real_neighbor(self):
        result = predict(self.model, [600,400,200]*2)
        example = result["nearest_training_example"]
        row = next(r for r in self.rows if r["id"]==example["id"])
        self.assertEqual(row["split"], "train")
        self.assertEqual(row["label"], result["candidate"])
        self.assertEqual(row["intervals_ms"], example["intervals_ms"])
        rms = (sum(v*v for v in result["log_ratio_residuals"])/6)**0.5
        self.assertAlmostEqual(rms, result["distance"], places=12)

    def test_data_provenance(self):
        with (ROOT/"data/provenance.csv").open() as f:
            tracks = {r["group"]:r for r in csv.DictReader(f)}
        for row in self.rows:
            p = tracks[row["group"]]
            t = list(map(int,p["onset_ticks"].split()))
            scale = {"recorded":1, "scaled-fast":.72, "scaled-slow":1.37}[row["source"]]
            for value,a,b in zip(row["intervals_ms"], t, t[1:]):
                expected = (b-a)*int(p["quarter_us"])*scale/int(p["ppq"])/1000
                self.assertLessEqual(abs(expected-value), 0.00000501)

    def test_illegal_inputs(self):
        for row in ([1]*7,[1]*5,[0]*6,[-1]*6,[math.inf]*6,[math.nan]*6):
            with self.assertRaises(ValueError):
                features(row)

    def test_group_cannot_cross_split(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/'leak.csv'
            data = DATA.read_text().splitlines()
            header, original, sibling = data[:3]
            path.write_text('\n'.join((header, original, sibling.replace(',train,',',test,')))+'\n')
            with self.assertRaisesRegex(ValueError, "crosses splits"):
                read_data(path)

    def test_shifted_training_and_inference(self):
        altered = [r | {"intervals_ms": roll(r["intervals_ms"], i%6)} for i, r in enumerate(self.rows)]
        model = fit(altered)
        for label, phrase in (("skip", [600,400,200]*2), ("lilt", [400,200]*3)):
            for i in range(6):
                self.assertEqual(predict(model, roll(phrase, i))["prediction"], label)
        legacy = fit(self.rows, "anchored") | {"format":"motif/1"}
        legacy.pop("phase")
        validate_model(legacy)
        self.assertEqual(predict(legacy, [600,400,200]*2)["phase"], "anchored")
        self.assertEqual(predict(legacy, [600,400,200]*2)["prediction"], "skip")

    def test_ambiguous_rotations(self):
        rows = []
        for label, rhythm in (("down", [400,200]*3), ("up", [200,400]*3)):
            for i, multiplier in enumerate([1,0.9]):
                rows.append(dict(label=label, group=label+str(i), split="train", id=label+str(i),
                                 intervals_ms=[x*multiplier for x in rhythm]))
        self.assertEqual(predict(fit(rows,"anchored"), [400,200]*3)["prediction"], "down")
        tied = predict(fit(rows,"cyclic"), [400,200]*3)
        self.assertEqual(tied["prediction"], "unknown")
        self.assertIn("competing_class_too_close", tied["reasons"])

    def test_exact_nearest_across_takes(self):
        first = next(r for r in self.rows if r["split"] == "train")
        original = [r for r in self.rows if r["group"] != first["group"]]
        for i, values in enumerate(([200]*6, [200]*6, [210,198,203,198,200,201])):
            original.append(first | {"id": f"take-{i}", "intervals_ms": values})
        result = predict(fit(original), [210,198,203,198,200,201])
        self.assertEqual(result["nearest_training_example"]["id"], "take-2")
        self.assertAlmostEqual(result["nearest_example_distance"], 0)

    def test_malformed_saved_model(self):
        for radius in (-1, math.nan, math.inf, "0.4", True):
            model = json.loads(json.dumps(self.model))
            model["classes"]["even"]["radius"] = radius
            with self.assertRaisesRegex(ValueError, "radius"):
                validate_model(model)
        model = json.loads(json.dumps(self.model))
        model["classes"]["even"]["examples"][0]["intervals_ms"] = [None]*6
        with self.assertRaisesRegex(ValueError, "intervals"):
            validate_model(model)

    def test_cli_reopen(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"model.json"
            def cli(*args):
                return subprocess.run([sys.executable,str(ROOT/"run.py"),*args], cwd=d,
                                      check=True, capture_output=True, text=True)
            cli("train","--data",str(DATA),"--out",str(path))
            result = json.loads(cli("predict","--model",str(path),*map(str,[600,400,200]*2)).stdout)
            self.assertEqual(result["prediction"], "skip")
            unknown = json.loads(cli("predict","--model",str(path),*map(str,[100,1500,75,500,80,70])).stdout)
            self.assertEqual(unknown["prediction"], "unknown")
            self.assertIn("outside_class_radius", unknown["reasons"])


if __name__ == "__main__":
    unittest.main()
