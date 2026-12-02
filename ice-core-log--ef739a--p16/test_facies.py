import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from facies import partition, read_logs
from tree import Sample, fit, metrics, predict, prune, validate_model


HERE = Path(__file__).resolve().parent
def row(v, label="A", well="T", depth="1"):
    return Sample(well, depth, label, (v, None))


class TreeTests(unittest.TestCase):
    def setUp(self):
        self.train = [row(x,"A" if x < 3 else "B") for x in range(6)]
        self.model = fit(self.train, ["x","empty"], 3, 1)

    def test_gain_and_paths(self):
        root = self.model["tree"]
        self.assertEqual((root["feature"],root["threshold"]),(0,2.5))
        for value, expected, op in [(2.5,"A","<="),(2.5001,"B",">")]:
            p = predict(self.model, row(value))
            self.assertEqual((p["predicted"],p["path"][0]["operator"]),(expected,op))
            self.assertEqual(sum(p["leaf_counts"].values()),3)

    def test_missing_and_train_only(self):
        train = [Sample("T", str(i), y, (v, 0.,None)) for i,(v,y) in enumerate(
            [(1,"A"),(None,"A"),(2,"A"),(9,"B"),(10,"B")])]
        m = fit(train, ["x","aux","empty"], 8, 1)
        self.assertEqual(m["medians"], [5.5,0.,None])
        r = Sample("other","777","", (None,0.,999.))
        step = predict(m,r)["path"][0]
        self.assertIsNone(step["observed"])
        self.assertEqual(step["used"],5.5)
        self.assertIsNone(predict(m,Sample("other","999","", (None,None,7.)))["predicted"])
        self.assertEqual(fit([row(1e308),row(1.7e308)],["x","empty"],1,1)["medians"][0],1.35e308)

    def test_reduced_error_tie_and_supported_split(self):
        grown = copy.deepcopy(self.model)
        kept = prune(grown, [row(0,"A"),row(5,"B")])
        self.assertFalse(kept[-1]["collapsed"])
        for val in [[row(0,"A")], [row(5,"A")]]:
            m = copy.deepcopy(self.model)
            audit = prune(m,val)
            self.assertTrue(audit[-1]["collapsed"])
            self.assertNotIn("feature",m["tree"])
            self.assertEqual(m["tree"]["prediction"],"A")

    def test_group_isolation(self):
        rows = [row(0,well="T"),row(1,well="V"),row(2,well="U")]
        base = {"train":["T"],"validation":["V"],"test":["U"]}
        self.assertEqual([r.well for r in partition(rows,base)["train"]],["T"])
        for name in ["t","unknown"]:
            with self.assertRaises(ValueError):
                partition(rows,{**base,"test":[name]})

    def test_metrics_absent_predictions_and_abstention(self):
        m = metrics(["A","A","B"], ["A","C",None])
        self.assertEqual(m["correct"],1)
        self.assertEqual(m["macro_f1"],1/3)
        self.assertEqual(sum(map(sum,m["matrix"])),3)

    def test_reject_incompatible_models(self):
        for edit in ["threshold","feature","counts","missing_child"]:
            m = copy.deepcopy(self.model)
            n = m["tree"]
            if edit == "threshold":
                n[edit] = float("inf")
            elif edit == "feature":
                n[edit] = 1
            elif edit == "counts":
                n[edit]["A"] += 1
            else:
                del n["right"]
            with self.assertRaises(ValueError):
                validate_model(m)

    def test_input_validation(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/"logs.csv"
            for sample in ["T,1,Inf,A","T,1,2,","T,x,2,A","T,1,2,A\nt,1.0,3,B"]:
                p.write_text("Well Name,Depth,x,Facies\n"+sample+"\n")
                with self.assertRaises(ValueError):
                    read_logs(p,["x"],True)

    def test_training_header_required_even_if_other_logs_available(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "logs.csv"
            path.write_text("Well Name,Depth,Facies,GR,RHOB\nA,1,X,3,\n")
            with self.assertRaisesRegex(ValueError, "RH0B"):
                read_logs(path,["GR","RH0B"],True)
            rows = read_logs(path,["GR","RHOB"],True)
            self.assertEqual(fit(rows,["GR","RHOB"],3,1)["medians"],[3,None])
            self.assertEqual(read_logs(path,["GR","ALT"],False)[0].values,(3,None))

    def test_full_workflow_and_leakage(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            def cli(*args, success=True):
                run = subprocess.run([sys.executable, "-B", str(HERE/"facies.py"), *map(str,args)],
                                     capture_output=True,text=True)
                self.assertEqual(run.returncode,0 if success else 2,run.stderr)
                return run.stdout
            data, split = path/"logs.csv", path/"split.json"
            split.write_text(json.dumps({"train":["A"],"validation":["B"],"test":["C"]}))
            header = "Well Name,Depth,x,y,Facies\n"
            ab = "A,1,0,1,sand\nA,2,2,1,shale\nB,1,0,1,sand\nB,2,2,1,shale\n"
            def build(test, dest):
                data.write_text(header+ab+test)
                cli("train",data,"--split",split,"--features","x","y","--min-leaf","1","--out",path/dest)
                return (path/dest/"model.json").read_bytes()
            before = build("C,1,0,1,sand\n","run")
            after = build("C,1,999,,previously-unseen-label\n","changed")
            self.assertEqual(before,after)
            model = path/"run/model.json"
            self.assertIn("x <= 1",cli("inspect",model))
            data.write_text("Well Name,Depth,y,Facies\nNew,1,1,future-secret\nNew,2,,future-secret\n")
            pred = path/"pred.jsonl"
            pred.write_text(cli("predict",model,data))
            records = [json.loads(l) for l in pred.read_text().splitlines()]
            self.assertEqual([r["predicted"] for r in records],["sand",None])
            self.assertEqual(records[0]["path"][0]["used"],1.0)
            edits = path/"review.csv"
            header = "Well Name,Depth,Expected,Corrected,Reason,Model SHA256\n"
            one = f"New,1.0,sand,shale,core inspection,{records[0]['model_sha256']}\n"
            edits.write_text(header+one)
            result = [json.loads(l) for l in cli("correct",pred,edits).splitlines()]
            self.assertEqual((result[0]["predicted"],result[0]["interpretation"]),("sand","shale"))
            self.assertEqual(result[0]["path"],records[0]["path"])
            for body in [one.replace("sand","stale"),one.replace("1.0","9"),one+one,one.replace("core inspection","")]:
                edits.write_text(header+body)
                self.assertEqual(cli("correct",pred,edits,success=False),"")
            cli("train",data,"--split",split,"--out",path/"run",success=False)

    def test_crosscheck_outer_wells_never_fit_their_own_model(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/"data.csv"
            header = "Well Name,Depth,x,Facies\n"
            rows = [f"{w},{i},{i+offset},{'sand' if i == 0 else 'shale'}\n"
                    for offset,w in enumerate("ABCD") for i in (0,1)]
            def run(lines):
                p.write_text(header+"".join(lines))
                return subprocess.run([sys.executable,"-B",str(HERE/"facies.py"),"crosscheck",
                                       str(p),"--features","x","--min-leaf","1"],
                                      capture_output=True,text=True)
            result = json.loads(run(rows).stdout)
            self.assertEqual((len(result["folds"]),result["pooled"]["pruned"]["samples"]),(4,8))
            for fold in result["folds"]:
                groups = [fold["test_well"],*fold["validation_wells"],*fold["train_wells"]]
                self.assertEqual((len(groups),set(groups)),(4,set("ABCD")))
            first = result["folds"][0]
            self.assertEqual(first["training_medians"],{"x":3.5})
            self.assertEqual(first["validation_wells"],["B","C"])
            changed = ["A,0,9999,unseen\n","A,1,-9999,unseen\n",*rows[2:]]
            repeated = json.loads(run(changed).stdout)["folds"][0]
            for field in ("training_medians","leaves_grown","leaves_pruned","majority_label"):
                self.assertEqual(first[field],repeated[field])
            invalid = run(rows[:6])
            self.assertEqual(invalid.returncode,2)
            self.assertIn("at least four",invalid.stderr)

    def test_frozen_benchmark(self):
        m = validate_model(json.loads((HERE/"evidence/force-run/model.json").read_text()))
        data = read_logs(HERE/"data/force.csv",m["features"],True)
        groups = partition(data,json.loads((HERE/"data/split.json").read_text()))
        labels = [r.label for r in groups["test"]]
        actual = metrics(labels,[predict(m,r)["predicted"] for r in groups["test"]])
        saved = json.loads((HERE/"evidence/force-run/metrics.json").read_text())
        self.assertEqual(actual,saved["test"]["pruned"])
        self.assertEqual(actual["samples"],919)


if __name__ == "__main__":
    unittest.main()
