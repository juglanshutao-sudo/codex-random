from pathlib import Path
import csv
import json
import sqlite3
import tempfile
import unittest
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import steel


class Workflow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.temp.name) / "training"
        steel.train(ROOT / "data/uci-steel.zip", cls.out)
        cls.model = steel.load_model(cls.out / "model.json")

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_evaluation_reproducible_and_disjoint(self):
        ev = json.loads((self.out / "evaluation.json").read_text())
        with (self.out / "splits.csv").open() as f:
            ids = list(csv.DictReader(f))
        self.assertEqual(len({r["case_id"] for r in ids}), 1941)
        self.assertEqual(set(r["split"] for r in ids), {"train","temperature","policy","test"})
        self.assertGreater(ev["test"]["macro_f1"], ev["majority_baseline"]["macro_f1"])
        self.assertEqual(sum(map(sum, ev["test"]["confusion"])), ev["test"]["n"])

    def test_explanation_review_and_atomic_import(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp)/"cases.sqlite"
            with (self.out/"example.csv").open() as f:
                rows = list(csv.DictReader(f))
            sample = self.out/"example.csv"
            steel.ingest(db, self.model, sample)
            steel.ingest(db, self.model, sample)
            ci = rows[0]["case_id"]
            before = steel.detail(db, ci)
            ex = before["prediction"]
            margin = ex["intercept_margin"] + sum(ex["contributions"].values())
            ps = [p for _,p in ex["ranking"]]
            self.assertAlmostEqual(margin, np.log(ps[0]/ps[1]), 8)
            steel.review(db, ci, 0, "Other_Faults", "reviewed surface")
            self.assertRaises(ValueError, steel.review, db, ci, 0, "Stains", "stale")
            after = steel.detail(db, ci)
            self.assertEqual(before["prediction"], after["prediction"])
            self.assertEqual(after["review_history"][0]["label"], "Other_Faults")
            self.assertEqual(after["revision"], 1)
            bad = Path(tmp)/"bad.csv"
            rows[0]["case_id"] = "new-first"
            rows[1][self.model["features"][0]] = "nan"
            with bad.open("w") as f:
                w=csv.DictWriter(f, fieldnames=list(rows[0]));w.writeheader();w.writerows(rows[:2])
            self.assertRaises(ValueError, steel.ingest, db, self.model,bad)
            with sqlite3.connect(db) as conn:
                self.assertEqual(conn.execute("select count(*) from cases").fetchone()[0],len(rows))

    def test_rejects_modified_model(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"model.json"
            m=dict(self.model);m["temperature"]=99
            p.write_text(json.dumps(m))
            self.assertRaises(ValueError, steel.load_model,p)

    def test_physical_bounds_and_filtered_queue(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            with (self.out/"example.csv").open() as f:
                rows = list(csv.DictReader(f))
            db = folder/"queue.sqlite"
            steel.ingest(db,self.model,self.out/"example.csv")
            for low, high in [("X_Minimum","X_Maximum"),("Y_Minimum","Y_Maximum"),("Minimum_of_Luminosity","Maximum_of_Luminosity")]:
                good = dict(rows[0],case_id="must-roll-back")
                bad = dict(rows[1],case_id="reversed")
                bad[low],bad[high] = bad[high],bad[low]
                path = folder/"reversed.csv"
                with path.open("w",newline="") as f:
                    w = csv.DictWriter(f,fieldnames=list(bad))
                    w.writeheader()
                    w.writerows([good,bad])
                with self.assertRaisesRegex(ValueError, f"{low}.*{high}"):
                    steel.ingest(db,self.model,path)
                with self.assertRaisesRegex(ValueError,"unknown case"):
                    steel.detail(db,"must-roll-back")
            out = folder/"filtered.csv"
            steel.export_queue(db,out,action="defer",max_confidence=.95)
            with out.open() as f:
                subset = list(csv.DictReader(f))
            self.assertTrue(subset)
            self.assertTrue(all(r["action"] == "defer" and float(r["top_probability"]) <= .95 for r in subset))
            self.assertLess(len(subset),len(rows))

    def test_steel_grade_flags_require_a_single_valid_indicator(self):
        with (self.out/"example.csv").open() as f:
            row = next(csv.DictReader(f))
        for pair in ((0,0),(1,1),(.5,.5),(2,-1)):
            row["TypeOfSteel_A300"], row["TypeOfSteel_A400"] = pair
            with self.assertRaisesRegex(ValueError, "TypeOfSteel_A300.*TypeOfSteel_A400"):
                steel.predict(self.model,[float(row[name]) for name in steel.FEATURES])
        for first in (0,1):
            row["TypeOfSteel_A300"], row["TypeOfSteel_A400"] = first, 1-first
            self.assertEqual(len(steel.predict(self.model,[float(row[k]) for k in steel.FEATURES])["ranking"]),7)
