import itertools
import math
import unittest
from pathlib import Path

from alignment import BASELINE, check, decode, parameters, train
from score_step import corrected, evaluate, read, review_text

DIR = Path(__file__).resolve().parent


def take(s, p, path=None):
    record = {"piece":"probe","score":[[x,i] for i,x in enumerate(s)],
              "performance":[[x,i*0.7] for i,x in enumerate(p)]}
    if path is not None:
        record["path"] = path
    return record


def paths(n, m):
    if not n and not m:
        yield ""
    if n and m:
        for tail in paths(n-1, m-1):
            yield "M" + tail
    if n:
        for tail in paths(n-1,m):
            yield "D" + tail
    if m:
        for tail in paths(n,m-1):
            yield "I" + tail


class AlignmentTests(unittest.TestCase):
    def test_enumeration_with_uniform_paths(self):
        for n,m in itertools.product(range(4), repeat=2):
            rec = take([60]*n,[60]*m)
            pred = decode(rec,[0.]*10)
            all_paths = list(paths(n,m))
            self.assertAlmostEqual(pred["path_posterior"], 1/len(all_paths))
            for row in pred["rows"]:
                count = 0
                for path in all_paths:
                    s = p = 0
                    for op in path:
                        s += op != "I"
                        p += op != "D"
                        pair = (s if op != "I" else None, p if op != "D" else None)
                        count += pair == (row["score_id"],row["performance_id"])
                self.assertAlmostEqual(row["posterior"], count / len(all_paths))

    def test_nonuniform_exhaustive_optimum(self):
        rec = take([60,60,67],[60,65])
        gold = {}
        for path in paths(3,2):
            s = p = loss = 0
            for op in path:
                if op == "M":
                    loss += rec["score"][s][0] != rec["performance"][p][0]
                else:
                    loss += 1
                s += op != "I"
                p += op != "D"
            gold[path] = -loss
        pred = decode(rec,BASELINE)
        self.assertEqual(gold[pred["path"]],max(gold.values()))
        self.assertAlmostEqual(pred["path_posterior"],math.exp(max(gold.values()))/sum(map(math.exp,gold.values())))

    def test_labels_change_predictions(self):
        rec = take([60,66],[60],"MD")
        early = parameters(train([rec],35))
        late = parameters(train([{**rec,"path":"DM"}],35))
        self.assertEqual([decode(rec,w)["path"] for w in (early,late)],["MD","DM"])

    def test_rehearsal_ledger_and_invalid_corrections(self):
        rec = read(DIR/"examples/rehearsal.json")
        pred = decode(rec,parameters(read(DIR/"examples/model.json")))
        ledger = review_text(rec, pred)
        self.assertEqual(corrected(rec,ledger)["path"],pred["path"])
        body = ledger.replace("3\t-\n4\t3","3\t3\n4\t-")
        self.assertEqual(corrected(rec,body)["path"],"MMMDMMM")
        for bad in (ledger.replace("3\t-","5\t-"), ledger.rsplit("\n",2)[0], "score_id\tperformance_id\n-\t-"):
            with self.assertRaises(ValueError):
                corrected(rec,bad)

    def test_scaled_transposed_alias_blocked(self):
        rec = take([60,65],[60,65],"MM")
        m = train([rec],2)
        alias = {**rec,"piece":"another name","score":[[62,5],[67,7]]}
        with self.assertRaisesRegex(ValueError,"overlap"):
            evaluate([alias],m)

    def test_input_bounds(self):
        for s in ([[60,1],[60,1]], [[128,1]], [[60,float("nan")]], [[True,1]]):
            with self.assertRaises(ValueError):
                check({"piece":"invalid","score":s,"performance":[]})
        with self.assertRaises(ValueError):
            check(take([60]*300,[60]*300))
        with self.assertRaises(ValueError):
            check(take([60],[60],"D"),True)

    def test_model_reuse_matches_saved_evaluation(self):
        records = read(DIR/"examples/train.json")
        model = train(records)
        bundled = read(DIR/"examples/model.json")
        for a,b in zip(parameters(model), parameters(bundled)):
            self.assertAlmostEqual(a,b,places=11)
        fresh = evaluate(read(DIR/"examples/heldout.json"),model)
        self.assertEqual(fresh,read(DIR/"evidence/evaluation.json"))


if __name__ == "__main__":
    unittest.main()
