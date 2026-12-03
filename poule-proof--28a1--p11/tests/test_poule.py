"""Exercise the public CLI and inspect its exported CSVs."""
import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
FIX = BASE / "examples"

def records(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


class PublicCommand(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.work = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)

    def check(self, sample="alberta", bouts=None, paper=None, expect=0, label="report", roster=None):
        cmd = [sys.executable, str(BASE/"poule.py"), "audit",
               "--roster", str(roster or FIX/sample/"roster.csv"),
               "--bouts", str(bouts or FIX/sample/"bouts.csv"), "--out", str(self.work/label)]
        if paper:
            cmd += ["--paper", str(paper)]
        ret = subprocess.run(cmd,capture_output=True,text=True)
        self.assertEqual(ret.returncode, expect, ret.stdout + ret.stderr)
        return self.work/label

    def test_alberta_worked_sheet_all_places(self):
        out = self.check(paper=FIX/"alberta/paper.csv")
        seeds = records(out/"seeds.csv")
        observed = [(r["id"],r["V"],r["TS"],r["TR"],r["IND"]) for r in seeds]
        self.assertEqual(observed,[("C3","3","17","9","8"),("C1","3","17","13","4"),
                                   ("C5","2","12","11","1"),("C4","1","12","18","-6"),
                                   ("C2","1","10","17","-7")])
        cells = {(r["id"], r["opponent"]):r for r in records(out/"cells.csv")}
        self.assertEqual(len(cells),20)
        for key, actual in cells.items():
            mate = cells[key[::-1]]
            self.assertEqual((actual["TS"],actual["TR"]),(mate["TR"],mate["TS"]))
            self.assertEqual(actual["mark"],actual["paper_mark"])
        priority = cells["C2","C5"]
        self.assertEqual((priority["mark"],priority["bout_line"],priority["paper_line"]),("V3","bouts:8","paper:9"))
        grid = records(out/"pool-01.csv")
        self.assertEqual((grid[1]["5"],grid[4]["2"],grid[1]["2"]),("V3","D3","×"))

    def test_unequal_pool_sizes(self):
        out = self.check("mixed")
        rows = records(out/"seeds.csv")
        by_id = {r["id"]:r for r in rows}
        self.assertEqual(len(rows),13)
        self.assertEqual((by_id["A2"]["V/M"],by_id["B3"]["V/M"]),("4/5","4/6"))
        self.assertLess(int(by_id["A2"]["rank_from"]),int(by_id["B3"]["rank_from"]))
        for fn in ("pool-01.csv","pool-02.csv"):
            pool = records(out/fn)
            self.assertEqual(sum(int(r["TS"]) for r in pool),sum(int(r["TR"]) for r in pool))

    def test_third_criterion_and_pending_draw(self):
        out = self.check("ties")
        for r in records(out/"seeds.csv"):
            observed = (r["V/M"],r["IND"],r["TS"],r["rank_from"],r["rank_to"],r["status"])
            self.assertEqual(observed, ("1/2","0","9","1","3","待抽签") if r["pool"]=="U" else
                             ("1/2","0","7","4","6","待抽签"))

    def test_reversed_winner_and_scores_against_independent_paper(self):
        out = self.check(bouts=FIX/"errors/reversed.csv",paper=FIX/"alberta/paper.csv",expect=2)
        issues = records(out/"issues.csv")
        self.assertEqual([(i["code"],i["source"]) for i in issues],[("MISMATCH","paper:2"),("MISMATCH","paper:6")])
        self.assertFalse(records(out/"seeds.csv"))

    def test_missing_withdrawal_and_repeated_pair(self):
        for name, code in (("missing","MISSING_BOUT"),("withdrawn","REFER")):
            out = self.check(bouts=FIX/f"errors/{name}.csv",expect=2,label=name)
            self.assertEqual(records(out/"issues.csv")[0]["code"],code)
            self.assertFalse(records(out/"seeds.csv"))
        p = self.work/"duplicate.csv"
        p.write_text((FIX/"alberta/bouts.csv").read_text()+"C,C2,C1,4,5,C1,FENCED\n")
        out = self.check(bouts=p,expect=2)
        self.assertEqual(records(out/"issues.csv")[0]["code"],"DUP_BOUT")

    def test_invalid_score_priority_and_winner(self):
        src = (FIX/"alberta/bouts.csv").read_text()
        for i,(old,new,code) in enumerate((
            ("5,4,C1","5,4,C2","WINNER"),("5,4,C1","6,4,C1","SCORE"),
            ("3,3,C2,PRIORITY","3,3,C2,FENCED","TIE_SCORE"),
            ("3,3,C2,PRIORITY","5,5,C2,PRIORITY","TIE_SCORE"))):
            p = self.work/"invalid.csv"
            p.write_text(src.replace(old,new,1))
            out = self.check(bouts=p,expect=2,label=str(i))
            self.assertEqual(records(out/"issues.csv")[0]["code"],code)

    def test_incomplete_paper_and_existing_output(self):
        p = self.work/"paper.csv"
        p.write_text("\n".join((FIX/"alberta/paper.csv").read_text().splitlines()[:-1])+"\n")
        out = self.check(paper=p,expect=2)
        self.assertEqual(records(out/"issues.csv")[0]["code"],"MISSING_CELL")
        self.check(expect=3)
        self.assertFalse(records(out/"seeds.csv"))

    def test_structural_input_problems(self):
        p = self.work/"roster.csv"
        p.write_text("pool,seat,id,name\nC,1,C1,甲\nC,1,C2,乙\nD,1,C1,丙\n")
        out = self.check(roster=p, expect=2)
        codes = [r["code"] for r in records(out/"issues.csv")]
        self.assertEqual(codes.count("DUP_ROSTER"),2)
        self.assertIn("PAIR",codes)
        self.assertIn("SMALL_POOL",codes)
        p.write_text("pool,name\nC,甲\n")
        out = self.check(roster=p, expect=2,label="bad_header")
        self.assertEqual(records(out/"issues.csv")[0]["code"],"HEADER")


if __name__=="__main__":
    unittest.main()
