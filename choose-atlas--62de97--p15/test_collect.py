import itertools
import json
from pathlib import Path
import tempfile
import unittest

from atlas import collect, connect, init, step


class Delivery(unittest.TestCase):
    def make(self, base, n, k, parts, labels=None):
        base.mkdir()
        paths = [base / f"{part}.sqlite" for part in range(parts)]
        for part, path in enumerate(paths):
            init(path,n,k,parts,part,labels)
            db = connect(path)
            try:
                step(db,10_000)
            finally:
                db.close()
        return paths

    def test_full_partial_and_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            paths = self.make(base/"small",4,2,9)
            out = base/"combined.jsonl"
            self.assertEqual(collect(paths[::-1],output=out)["rows"],"6")
            rows = [json.loads(line) for line in out.read_text().splitlines()]
            self.assertEqual([(r["rank"], tuple(r["items"])) for r in rows],
                             [(str(i),c) for i,c in enumerate(itertools.combinations(range(4),2))])
            self.assertEqual(collect(paths[2:5],part_range=(2,5))["start"],"2")
            self.assertEqual(collect(paths[6:],part_range=(6,9))["rows"],"0")
            for invalid in (paths[:-1], [*paths, paths[-1]], [paths[0],*paths[2:]]):
                with self.assertRaises(ValueError): collect(invalid)
            with self.assertRaises(ValueError): collect(paths,output=out)

    def test_universe_and_unfinished(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            labels=base/"labels.json"
            labels.write_text('["A","B","C"]')
            a=self.make(base/"a",3,2,2,labels)
            labels.write_text('["B","A","C"]')
            b=self.make(base/"b",3,2,2,labels)
            with self.assertRaisesRegex(ValueError,"inconsistent"): collect([a[0],b[1]])
            with self.assertRaisesRegex(ValueError,"ordered universe"): collect(a, universe=labels)
            db=connect(b[1])
            db.execute("UPDATE job SET cursor=lo")
            db.commit()
            db.close()
            with self.assertRaisesRegex(ValueError,"incomplete"): collect(b)

    def test_late_error_is_atomic(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            paths=self.make(base/"a",5,2,2)
            db=connect(paths[-1])
            db.execute('UPDATE output SET items="[0,1]" WHERE rank="9"')
            db.commit()
            db.close()
            out=base/"new.jsonl"
            with self.assertRaisesRegex(ValueError,"rank 9"): collect(paths,output=out)
            self.assertFalse(out.exists())

    def test_v1_jobs(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths=self.make(Path(tmp)/"old",5,2,2)
            for path in paths:
                db=connect(path)
                db.execute("DROP TABLE partition")
                db.commit()
                db.close()
            self.assertEqual(collect(paths[::-1])["universe"],"legacy-positions")
            with self.assertRaisesRegex(ValueError,"missing final ranks"): collect(paths[:1])
