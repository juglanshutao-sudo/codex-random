import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from recall import run, InputError

ROOT = Path(__file__).resolve().parents[1]
REAL = ROOT/"examples/u1488/case"


def dump(path, rows):
    with path.open("w", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows(rows)


def read(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


class Recall(unittest.TestCase):
    def setUp(self):
        self.scratch = tempfile.TemporaryDirectory()
        self.addCleanup(self.scratch.cleanup)
        self.root = Path(self.scratch.name)
        self.c = self.root/"fixture"
        self.c.mkdir()
        self.o = self.root/"report"
        (self.c/"case.json").write_text(json.dumps(dict(expedition="X", site="S",old="v1",new="v2",model="core_translation")))
        for version, off, s in [("old","1",0),("new","1.35",6)]:
            folder = self.c/version
            folder.mkdir()
            dump(folder/"offsets.csv",[["hole","core","offset_m"],["A","1H",off],["B","1H",off]])
            dump(folder/"splice.csv",[["segment_id","hole","core","from_csf_m","to_csf_m"],
                                      ["top","B","1H","9",str(10+s/100)],["base","A","1H",str(10+s/100),"11"]])
        dump(self.c/"sections.csv",[["hole","core","section","top_csf_m","length_cm"],
                                    ["A","1H","1",10,100],["B","1H","1",10,100]])
        self.header = ["sample_id","hole","core","section","top_cm","bottom_cm","value"]
        dump(self.c/"samples.csv",[self.header,["One","A","1H","1",0,10,"001.0"],
                                   ["Two","B","1H","1",0,10,"01.00"]])

    def test_physical_identity_and_coverage(self):
        run(self.c,self.o)
        a,b = read(self.o/"ledger.csv")
        self.assertEqual((a["decision"],a["shift_m"],a["new_selected_cm"],a["new_fraction"],a["value"]),
                         ("lost","0.35","4","0.400000","001.0"))
        self.assertEqual((b["decision"],b["old_fraction"],b["new_fraction"]),("gained","0.000000","0.600000"))
        pieces=read(self.o/"pieces.csv")
        self.assertEqual([(p["from_cm"],p["to_cm"],p["new_status"]) for p in pieces[:2]],
                         [("0","6","other_core"),("6","10","selected")])

    def test_reverse_swaps_report(self):
        run(REAL,self.o)
        rev = self.root/"reverse"
        run(REAL,rev,True)
        for f,b in zip(read(self.o/"ledger.csv"),read(rev/"ledger.csv")):
            self.assertEqual(f["sample_id"],b["sample_id"])
            self.assertEqual(f["old_fraction"],b["new_fraction"])
            self.assertEqual(f["old_top_m"],b["new_top_m"])
            self.assertAlmostEqual(float(f["shift_m"]),-float(b["shift_m"]))

    def test_published_and_constructed_examples(self):
        m = run(REAL,self.o)
        ledger={r["sample_id"]:r for r in read(self.o/"ledger.csv")}
        r=ledger["U1488A-14H-3-113-115"]
        self.assertEqual((r["old_top_m"],r["new_top_m"],r["old_selected_cm"],r["new_selected_cm"]),
                         ("134.62","135.04","2","0"))
        r=ledger["demo-tie-band"]
        self.assertEqual((r["new_fraction"],r["old_fraction"]),("0.500000","0.000000"))
        self.assertEqual(m["samples"],103)
        self.assertEqual(sum(len(json.loads(r["measurements"])) for r in ledger.values()),107)

    def test_points_at_tie_and_terminal(self):
        dump(self.c/"samples.csv",[self.header,["at","A","1H","1",6,6,""],["end","A","1H","1",100,100,""]])
        run(self.c,self.o)
        for r in read(self.o/"ledger.csv"):
            self.assertEqual((r["new_fraction"],r["new_selected_cm"]),("1.000000","0"))

    def test_overlap_and_internal_gap(self):
        dump(self.c/"new"/"splice.csv",[["segment_id","hole","core","from_csf_m","to_csf_m"],
                                        ["p","A","1H",10,"10.03"],["q","B","1H","10.02","10.05"],
                                        ["r","A","1H","10.08",11]])
        run(self.c,self.o)
        a=read(self.o/"ledger.csv")[0]
        self.assertEqual((a["new_selected_cm"],a["new_fraction"]),("5","0.500000"))
        self.assertIn("new_overlap_selected",a["review_flags"])
        self.assertIn("new_gap",a["review_flags"])

    def test_missing_inputs_leave_trace(self):
        dump(self.c/"samples.csv",[self.header,["missing","","","","","","7"]])
        run(self.c,self.o)
        self.assertEqual(read(self.o/"ledger.csv")[0]["review_flags"],"missing_section")

    def test_bad_interval_and_duplicate_header_fail_without_partial_output(self):
        for rows in [[self.header,["bad","A","1H","1",90,120,""]],[self.header+["sample_id"]],
                     [self.header,["bad","B","1H","1","NaN",10,""]]]:
            dump(self.c/"samples.csv",rows)
            with self.assertRaises(InputError):
                run(self.c,self.o)
            self.assertFalse(self.o.exists())

    def test_unknown_model_and_existing_output(self):
        (self.c/"case.json").write_text('{"model":"stretch"}')
        with self.assertRaisesRegex(InputError,"nonlinear"):
            run(self.c,self.o)
        self.o.mkdir()
        (self.o/"notes").write_text("keep")
        with self.assertRaisesRegex(InputError,"already exists"):
            run(REAL,self.o)
        self.assertEqual((self.o/"notes").read_text(),"keep")

    def test_rebuild_matches_every_input(self):
        clone=self.root/"rebuilt"
        subprocess.run([sys.executable,"-B",str(REAL.parent/"rebuild.py"),str(clone)],check=True)
        for source in REAL.rglob("*"):
            if source.is_file():
                self.assertEqual(source.read_bytes(),(clone/source.relative_to(REAL)).read_bytes())

    def test_cli_replays_checked_in_evidence(self):
        subprocess.run([sys.executable,"-B",str(ROOT/"recall.py"),str(REAL),str(self.o)],check=True,capture_output=True)
        for p in self.o.iterdir():
            self.assertEqual(p.read_bytes(),(ROOT/"evidence/demo"/p.name).read_bytes())


if __name__ == "__main__":
    unittest.main()
