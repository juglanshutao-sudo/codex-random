import csv
import io
import json
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from itertools import permutations
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

import ledger as L
import vintage

ROOT = Path(__file__).resolve().parent
HEADER = b"key,period,op,value\n"

class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.path = self.root/"report.db"
        L.initialize(self.path, "USD", 2, "day", "month")
        self.db = L.connect(self.path)
        self.addCleanup(self.db.close)
        self.old, self.new = "2025-02-01", "2025-04-01"
        self.q = dict(old=self.old, new=self.new, start="2025-01", end="2025-02")

    def add(self, day, mode, rows, replace=None):
        return L.ingest(self.db, day, mode, "local.csv", HEADER+rows, replace)

    def test_all_import_orders(self):
        order = [("2025-02-01","full","february"), ("2025-03-01","patch","march"),
                 ("2025-04-01","full","april")]
        expected = ["219.35","118.35","206.10"]
        for index, case in enumerate(permutations(order)):
            path = self.root/str(index)
            L.initialize(path, "USD", 2, "day", "month")
            with closing(L.connect(path)) as db:
                for day, mode, stem in case:
                    f = ROOT/"examples"/"receipts"/(stem+".csv")
                    L.ingest(db, day, mode, f.name, f.read_bytes())
                for (day,_,_), amount in zip(order,expected):
                    result,_=L.report(db,self.old,day,"2025-01","2025-02")
                    self.assertEqual(result["after_sum"],amount)
                result, files = L.report(db,order[1][0],order[2][0],"2025-01","2025-02")
                self.assertEqual(result["difference"],"87.75")
                rows = list(csv.DictReader(io.StringIO(files["contributions.csv"].decode())))
                self.assertEqual([r["contribution"] for r in rows],["3.65","90.00","12.40","-18.30"])
                self.assertEqual((rows[-1]["after_state"],rows[-1]["after_line"]),("omitted",""))
                self.assertEqual(rows[1]["before_state"],"null")

    def test_conflict_retry_and_replacement(self):
        raw=b"a,2025-01,set,1.36\n"
        self.assertEqual(self.add(self.old,"full",raw),(1,"imported"))
        self.assertEqual(self.add(self.old,"full",raw),(1,"unchanged"))
        with self.assertRaises(L.Invalid):
            self.add(self.old,"patch",raw)
        with self.assertRaises(L.Invalid):
            self.add(self.old,"patch",raw,25)
        self.add(self.old,"full",b"a,2025-01,set,2.21\n",1)
        self.assertEqual(L.report(self.db,**self.q)[0]["after_sum"],"2.21")
        self.assertEqual(L.report(self.db,**self.q, revision=1)[0]["after_sum"],"1.36")
        self.assertEqual(self.db.execute("select count(*) from edition").fetchone()[0],2)

    def test_rejected_rows_are_atomic(self):
        for row in [b"a,2025-01,set,1.36\na,2025-01,null,\n",b"a,2025-00,set,2.0\n",
                    b"b,2025-01,set,0.001\n",b"a,2025-01,delete,\n",b"a,2025-01,null,0\n",
                    b"b,2025-01,set,NaN\n",b"a,2025-01,set,\n",b'"unterminated']:
            with self.assertRaises((L.Invalid,csv.Error)):
                self.add(self.old,"full",row)
        self.assertEqual(self.db.execute("select count(*) from edition").fetchone()[0],0)

    def test_arithmetic_beyond_decimal_context(self):
        self.add(self.old,"full",b"a,2025-01,set,1000000000000000000000000000000000.03\n")
        self.add(self.new,"full",b"a,2025-01,set,1000000000000000000000000000000000.04\nb,2025-02,set,-0.0200\n")
        self.assertEqual(L.report(self.db,**self.q)[0]["difference"],"-0.01")

    def test_empty_full_patch_and_tombstones(self):
        self.add(self.old,"full",b"a,2025-01,set,0.00\n")
        self.add("2025-03-01","patch",b"b,2025-02,null,\n")
        middle,_=L.report(self.db,self.old,"2025-03-01","2025-01","2025-02")
        self.assertEqual((middle["after_numeric"],middle["changed"],middle["difference"]),(1,1,"0.00"))
        self.add(self.new,"full",b"")
        after=L.snapshot(self.db,self.new,"2025-01","2025-02")
        self.assertEqual([v.state for v in after.values()],["omitted","omitted"])
        self.assertEqual(L.snapshot(self.db,"2024-01-01","2025-01","2025-02"),{})

    def test_mixed_grains_and_ranges_rejected(self):
        for q in [dict(old="2025-Q1"),dict(start="2025-Q1"),dict(end="2024-12"),dict(new="2025-02-30"),
                  dict(revision=1),dict(old="2026-01-01")]:
            with self.assertRaises(ValueError):
                L.report(self.db,**(self.q|q))

    def test_concurrent_import(self):
        def worker():
            with closing(L.connect(self.path)) as db:
                return L.ingest(db,self.old,"full","a.csv",HEADER+b"a,2025-01,set,1\n")
        with ThreadPoolExecutor(max_workers=4) as pool:
            result=[f.result() for f in [pool.submit(worker) for _ in range(4)]]
        self.assertEqual(result.count((1,"imported")),1)
        self.assertEqual(result.count((1,"unchanged")),3)

    def test_export_replay_and_tamper(self):
        self.add(self.old,"full",b"a,2025-01,set,1\n")
        self.add(self.old,"full",b"a,2025-01,set,3\n",1)
        dest=self.root/"original.zip"
        summary=vintage.export(self.db,dest,self.q)
        self.assertEqual(vintage.verify(dest),summary)
        with self.assertRaises(FileExistsError):
            vintage.export(self.db,dest,self.q)
        with ZipFile(dest) as z:
            original={k:z.read(k) for k in z.namelist()}
        for rewrite_hash in [False,True]:
            data=original.copy()
            data["after.csv"]+=b"changed"
            if rewrite_hash:
                m=json.loads(data["manifest.json"])
                m["sha256"]["after.csv"]=L.digest(data["after.csv"])
                data["manifest.json"]=vintage.json_bytes(m)
            corrupt=self.root/"edited.zip"
            with ZipFile(corrupt,"w") as z:
                for k,v in data.items():
                    z.writestr(k,v)
            with self.assertRaisesRegex(L.Invalid,"replay disagrees" if rewrite_hash else "hash mismatch"):
                vintage.verify(corrupt)

if __name__=="__main__":
    unittest.main()
