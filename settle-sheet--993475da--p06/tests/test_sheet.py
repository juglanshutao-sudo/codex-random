import copy
import json
import random
import tempfile
import unittest
from pathlib import Path

from audit import check
from ledger import read_json, tally
from settle import save_new

BASE = Path(__file__).resolve().parents[1]

class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.doc, self.sha = read_json(BASE / "examples/cabin.json")

    def verified(self, doc):
        result = tally(doc,self.sha)
        check(doc,self.sha,result)
        return result

    def test_documented_rent(self):
        rent,_ = read_json(BASE / "examples/rent.json")
        result = self.verified(rent)
        self.assertEqual(result["balances"], {"alex":65000,"bryan":-35000,"julia":-30000})

    def test_cabin(self):
        r = self.verified(self.doc)
        self.assertEqual(r["balances"], {"ada":14315,"bo":-6555,"cai":-8125,"dee":365})
        self.assertEqual(r["entries"][1]["shares"],{"bo":2798,"cai":2797})
        self.assertEqual(r["entries"][2]["shares"],{"bo":499,"cai":500})

    def test_missing_extra_precision_and_events(self):
        for invalid in (5, "1.000", "-", "1e0", "00.30", "0.00","１２","NaN"):
            doc = copy.deepcopy(self.doc)
            doc["events"][0]["paid"]["ada"] = invalid
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                tally(doc,self.sha)
        for update in ({"expense":"future"},{"received":{"ali":"0.01"}},{"received":{"ada":"400.02"}}):
            doc = copy.deepcopy(self.doc)
            doc["events"][3].update(update)
            with self.subTest(update=update), self.assertRaises(ValueError):
                tally(doc,self.sha)

    def test_verify_mutation(self):
        for field, new in (("balances",{}), ("transfers",[]), ("source_sha256","other")):
            r = tally(self.doc,self.sha)
            r[field] = new
            with self.assertRaises(ValueError):
                check(self.doc,self.sha,r)
        for i, key in ((0,"paid"),(0,"shares"),(3,"shares"),(4,"delta")):
            r = tally(self.doc,self.sha)
            m = r["entries"][i][key]
            p = next(iter(m))
            m[p] += 1
            with self.assertRaises(ValueError):
                check(self.doc,self.sha,r)

    def test_split_invariant_and_full_refunds(self):
        rng = random.Random(185)
        members = list(self.doc["members"])
        for _ in range(120):
            original = rng.randint(1,10000)
            total_back = rng.randint(1,original)
            paid = rng.choice(members)
            weights = {p:rng.randint(1,6) for p in members}
            self.doc["digits"] = 0
            self.doc["events"] = [
                {"id":"x","type":"expense","note":"X","paid":{paid:str(original)},"weights":weights},
                {"id":"y","type":"refund","note":"Y","expense":"x","received":{paid:str(total_back)}}]
            partial = self.verified(self.doc)
            if total_back != original:
                self.doc["events"].append({"id":"z","type":"refund","note":"Z","expense":"x","received":{paid:str(original-total_back)}})
            full = self.verified(self.doc)
            self.assertTrue(all(v == 0 for v in full["balances"].values()))
            if total_back > 1:
                self.doc["events"] = self.doc["events"][:2]
                self.doc["events"][1]["received"] = {paid:"1"}
                self.doc["events"].append({"id":"z","type":"refund","note":"Z","expense":"x","received":{paid:str(total_back-1)}})
                self.assertEqual(self.verified(self.doc)["balances"],partial["balances"])

    def test_zero_and_single_person(self):
        self.doc["events"] = []
        self.assertEqual(self.verified(self.doc)["transfers"],[])
        self.doc["events"].append({"id":"x","type":"expense","note":"Solo","paid":{"bo":"0.01"},"weights":{"bo":1}})
        self.assertEqual(self.verified(self.doc)["transfers"],[])

    def test_files_safe_to_reopen(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp)/"report.json"
            result = self.verified(self.doc)
            save_new(file,result)
            check(self.doc,self.sha,read_json(file)[0])
            with self.assertRaises(FileExistsError):
                save_new(file, {})
            self.assertEqual(json.loads(file.read_text()),result)
            file.write_text('{"x":1,"x":2}')
            with self.assertRaises(ValueError):
                read_json(file)
