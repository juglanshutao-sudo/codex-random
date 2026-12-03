import csv
from decimal import Decimal
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from rating_reach import Manifest, compare_tables, dump

ROOT = Path(__file__).resolve().parents[1]
LOGAN = ROOT / "examples/logan"
AT = "2026-09-08T22:41:02Z"


class Comparison(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        base = (ROOT / "examples/bench/base.rdb").read_text()
        base = '# //RETRIEVED: 2020-01-01 00:00:00\n' + base
        self.base = self.root/"base.rdb"
        self.base.write_text(base)
        self.exsa = self.root/"exsa.rdb"
        header = base.partition("INDEP\tDEP\tSTOR")[0]
        self.exsa.write_text(header+"INDEP\tSHIFT\tDEP\tSTOR\n16N\t16N\t16N\t1S\n"
                             "1.00\t.01\t12\t\n1.01\t.01\t16\t\n1.02\t.01\t20\t\n"
                             "1.03\t.01\t24\t\n1.04\t.01\t28\t\n")
        self.expanded = self.root/"exsa.json"
        self.config = self.root/"base.json"
        period = {"id":"case","start":"2020-01-01T00:00:00Z","end":"2021-01-01T00:00:00Z",
                  "basis":"gage_height","source":"Synthetic comparison with a known 0.01 ft shift"}
        for target, settings in [(self.config,dict(method="expanded_base",rating="base.rdb",rating_shift=".01")),
                                 (self.expanded,dict(method="expanded_shifted",rating="exsa.rdb"))]:
            target.write_text(dump(dict(schema="rating-reach/1",station="99999999",
                                        periods=[dict(period,**settings)])))
        self.out = self.root/"result.json"

    def compare(self, at="2020-01-01T00:00:00Z"):
        return subprocess.run([sys.executable,"-B",ROOT/"rating_reach.py","compare",
                               self.expanded,self.config,at,self.out],capture_output=True,text=True)

    def test_known_perturbation_and_export(self):
        baseline = self.compare()
        self.assertEqual(baseline.returncode,0,baseline.stderr)
        initial = json.loads(self.out.read_bytes())
        self.assertEqual(initial["summary"]["max_absolute"]["absolute_cfs"],"0")
        self.assertEqual(initial["summary"]["max_tie_count"],4)
        self.assertEqual(initial["summary"]["common_node_ranges"],
                         [{"first_ft":"1","last_ft":"1.03","count":4}])
        self.assertEqual(initial["rows"][-1]["reason"],"RATING_OUT_OF_RANGE")
        self.exsa.write_text(self.exsa.read_text().replace("1.02\t.01\t20","1.02\t.01\t22"))
        self.assertEqual(self.compare().returncode,0)
        modified = json.loads(self.out.read_bytes())
        peak = modified["summary"]["max_absolute"]
        self.assertEqual(peak,dict(stage_ft="1.02",absolute_cfs="2",base_minus_exsa_cfs="-2"))
        self.assertEqual(modified["summary"]["max_tie_count"],1)
        self.assertEqual([r for r in modified["rows"] if r["stage_ft"]!="1.02"],
                         [r for r in initial["rows"] if r["stage_ft"]!="1.02"])
        self.assertNotEqual(modified["inputs"]["exsa"]["sha256"]["rdb"],initial["inputs"]["exsa"]["sha256"]["rdb"])
        flat = self.root / "nodes.csv"
        subprocess.run([sys.executable,ROOT/"rating_reach.py","csv",self.out,flat],
                       capture_output=True,check=True)
        rows = list(csv.DictReader(io.StringIO(flat.read_text())))
        self.assertEqual([r["base_minus_exsa_cfs"] for r in rows],["0","0","-2","0",""])
        print("Synthetic check: 4/5 common nodes. Initial peak 0. "
              "Injected +2 cfs in EXSA at 1.02 ft; peak signed base minus EXSA = -2 cfs at 1.02 ft.")

    def test_real_public_nodes_and_rounding(self):
        result = compare_tables(Manifest(LOGAN/"expanded.json"),Manifest(LOGAN/"base.json"),AT)
        summary = result["summary"]
        self.assertEqual((summary["matched_nodes"],summary["exsa_nodes"]),(406,406))
        self.assertEqual(summary["max_absolute"]["stage_ft"],"2.91")
        self.assertLessEqual(Decimal(summary["max_absolute"]["absolute_cfs"]),Decimal(".005"))
        for row in result["rows"]:
            self.assertEqual(Decimal(row["exsa_cfs"]),Decimal(row["base_cfs"]).quantize(Decimal(".01")))

    def test_no_common_nodes_and_snapshot_mismatch(self):
        manifest = json.loads(self.config.read_bytes())
        manifest["periods"][0]["rating_shift"]="1.00"
        self.config.write_text(dump(manifest))
        self.assertEqual(self.compare().returncode,0)
        saved = self.out.read_bytes()
        summary = json.loads(saved)["summary"]
        self.assertEqual(summary["matched_nodes"],0)
        self.assertIsNone(summary["max_absolute"])
        self.assertEqual(summary["common_node_ranges"],[])
        self.assertEqual(self.compare(at="2021-01-01T00:00:00Z").returncode,2)
        self.base.write_text(self.base.read_text().replace("RETRIEVED: 2020","RETRIEVED: 2021"))
        self.assertEqual(self.compare().returncode,2)
        self.assertEqual(self.out.read_bytes(),saved)
