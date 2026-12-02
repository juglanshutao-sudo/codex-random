import csv
from itertools import permutations
import json
from pathlib import Path
import random
from tempfile import TemporaryDirectory
import unittest

from folio import REVIEW, apply, connect, context, csv_out, dump, export, initialize, review, validate_model
from linkage import FIELDS, assign, fit, ledger, levels, norm, score
from make_data import generate

DATA = Path(__file__).resolve().parent/"data"


def read(path):
    with path.open(encoding="utf-8",newline="") as f:
        return list(csv.DictReader(f))


class ModelTests(unittest.TestCase):
    def test_regenerate_every_input_byte(self):
        with TemporaryDirectory() as tmp:
            generate(Path(tmp))
            for f in DATA.glob("*.csv"):
                self.assertEqual(f.read_bytes(),(Path(tmp)/f.name).read_bytes())

    def test_missing_and_unicode(self):
        a = dict(name="Café–MICA",year="",place="",trade="loom")
        b = dict(name="cafe Mica",year="1830",place="",trade="Lôom")
        m = fit(DATA/"train_L.csv",DATA/"train_R.csv",DATA/"labels.csv")
        probability, lv, weights, odds = score(a,b,m,.5)
        self.assertEqual(lv, dict(name="exact",year="missing",place="missing",trade="exact"))
        self.assertEqual(weights["year"],0)
        self.assertAlmostEqual(odds,sum(weights.values()))
        self.assertAlmostEqual(probability,1/(1+2**(-odds)))
        validate_model(m)
        m["parameters"]["year"]["near"]["bits"] += .1
        with self.assertRaises(ValueError):
            validate_model(m)

    def test_assignment_against_exhaustive_oracle(self):
        rng = random.Random(41)
        for n in range(1,5):
            for m in range(1,5):
                for _ in range(12):
                    costs = [[rng.randrange(5) for _ in range(m)] for _ in range(n)]
                    picks = assign(costs)
                    self.assertEqual(len(set(i for i,j in picks)),len(picks))
                    self.assertEqual(len(set(j for i,j in picks)),len(picks))
                    best = max(sum(costs[i][j] for i,j in enumerate(p) if j<m)
                               for p in permutations(range(m+n),n))
                    self.assertEqual(sum(costs[i][j] for i,j in picks),best)

    def test_input_errors(self):
        with TemporaryDirectory() as tmp:
            f = Path(tmp)/"bad.csv"
            for body in ("", "id,name,name,year,place,trade,source\n",
                         "id,name,year,place,trade,source\na,b,183x,d,e,f\n",
                         "id,name,year,place,trade,source\na,b,,d,e,f\na,c,,d,e,g\n",
                         "id,name,year,place,trade,source\na,b\n"):
                f.write_text(body)
                with self.assertRaises(ValueError):
                    ledger(f)
            l = read(DATA/"train_L.csv")[0]["id"]
            r = read(DATA/"train_R.csv")[0]["id"]
            f.write_text(f"left_id,right_id,match\n{l},{r},1\n")
            with self.assertRaisesRegex(ValueError,"requires both"):
                fit(DATA/"train_L.csv",DATA/"train_R.csv",f)
            f.write_text("left_id,right_id,match\nUNKNOWN,OOPS,1\n")
            with self.assertRaisesRegex(ValueError,"unknown"):
                fit(DATA/"train_L.csv",DATA/"train_R.csv",f)


class EditorialTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        path = self.base/"model"
        path.write_text(dump(fit(DATA/"train_L.csv",DATA/"train_R.csv",DATA/"labels.csv")))
        self.case = self.base/"case.db"
        initialize(path, DATA/"heldout_L.csv",DATA/"heldout_R.csv",self.case,.5,.02,.75)
        self.sheet = self.base/"sheet.csv"
        review(self.case,self.sheet)
        self.rows = read(self.sheet)

    def changes(self, name, rows):
        f = self.base/name
        csv_out(f,REVIEW,rows)
        return f

    def test_atomic_conflict_then_reopen_and_immutable_export(self):
        row = next(r for r in self.rows if r["conflict"]=="yes" and
                   any(s["left_id"]==r["left_id"] and s["right_id"]!=r["right_id"] for s in self.rows))
        rival = next(s for s in self.rows if s["left_id"]==row["left_id"] and s["right_id"]!=row["right_id"])
        row.update(decision="accept",note="leaf, first reading")
        rival["decision"]="accept"
        with self.assertRaisesRegex(ValueError,"collide"):
            apply(self.case,self.changes("bad.csv",[row,rival]),"unit editor")
        self.assertEqual(apply(self.case,self.changes("good.csv",[row]),"unit editor"),(1,1))
        with self.assertRaisesRegex(ValueError,"stale"):
            apply(self.case,self.sheet,"late reader")
        review(self.case,self.base/"fresh.csv")
        fresh = read(self.base/"fresh.csv")
        for r in fresh:
            if (r["left_id"],r["right_id"])==(row["left_id"],row["right_id"]):
                r.update(decision="pending",note="second reading")
            if (r["left_id"],r["right_id"])==(rival["left_id"],rival["right_id"]):
                r.update(decision="accept",note="alternate folio")
        self.assertEqual(apply(self.case,self.changes("revision.csv",fresh),"other editor"),(2,2))
        out = self.base/"published"
        self.assertEqual(export(self.case,out),(1,118,3))
        self.assertEqual(read(out/"links.csv")[0]["right_source"],rival["right_source"])
        self.assertEqual({r["editor"] for r in read(out/"history.csv")},{"unit editor","other editor"})
        self.assertEqual(len(json.loads((out/"manifest.json").read_text())["sha256"]["left"]),64)
        with self.assertRaises(ValueError):
            export(self.case,out)
        with self.assertRaises(FileExistsError):
            review(self.case,self.sheet)

    def test_prior_only_pair_is_never_proposed(self):
        source = self.base/"blank.csv"
        source.write_text("id,name,year,place,trade,source\nx,,,,,leaf-1\n")
        target = self.base/"blank-case"
        initialize(self.base/"model",source,source,target,.5,.02,.75)
        dest = self.base/"blank-review.csv"
        review(target,dest)
        row, = read(dest)
        self.assertEqual(float(row["model_probability"]),.75)
        self.assertEqual(row["suggested"],"no")
        self.assertTrue(all(row[f+"_level"]=="missing" for f in FIELDS))

    def test_changed_evidence_and_noop(self):
        self.assertEqual(apply(self.case,self.sheet,"reader"),(0,0))
        row = self.rows[0]
        row["left_source"] = "altered"
        with self.assertRaisesRegex(ValueError,"evidence changed"):
            apply(self.case,self.changes("edit.csv",[row]),"reader")


if __name__ == "__main__":
    unittest.main()
