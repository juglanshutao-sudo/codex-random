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

    def test_single_csv_carries_evidence_scope_and_draw_independently(self):
        p = self.work/"one_touch.csv"
        original = (FIX/"alberta/bouts.csv").read_text()
        p.write_text(original.replace("C,C1,C2,5,4,C1", "C,C1,C2,5,1,C1"))
        single = self.check(bouts=p, label="single")
        self.assertEqual({r["evidence"] for r in records(single/"seeds.csv")}, {"仅据逐场输入"})
        matched = self.check(paper=FIX/"alberta/paper.csv", label="matched")
        self.assertEqual({r["evidence"] for r in records(matched/"seeds.csv")}, {"逐场与独立纸格相符"})
        pending = self.check("ties", label="ties")
        self.assertTrue(all(r["status"] == "待抽签" and r["evidence"] == "仅据逐场输入"
                            for r in records(pending/"seeds.csv")))
        held = self.check(bouts=p, paper=FIX/"alberta/paper.csv", expect=2, label="held")
        self.assertFalse(records(held/"seeds.csv"))
        issue, = records(held/"issues.csv")
        self.assertIn("bouts:2/right_score", issue["detail"])
        self.assertEqual(issue["source"], "paper:6")

    def test_conflict_impact_includes_indirect_rank_shift_and_no_seed(self):
        out = self.check(bouts=FIX/"errors/reversed.csv",paper=FIX/"alberta/paper.csv",expect=2)
        rows = {r["affected_id"]:r for r in records(out/"comparison.csv")}
        self.assertEqual(set(rows),{"C1","C2","C4"})
        indirect = rows["C4"]
        self.assertEqual((indirect["reason"],indirect["bout_rank_from"],indirect["paper_rank_from"]),
                         ("区间受波及","5","4"))
        self.assertEqual((rows["C1"]["bout_IND"],rows["C1"]["paper_IND"]),("2","4"))
        self.assertEqual((indirect["bout_source"],indirect["paper_a_source"],indirect["paper_b_source"]),
                         ("bouts:2","paper:2","paper:6"))
        self.assertFalse(records(out/"seeds.csv"))

    def test_impact_stops_for_many_differences_missing_or_incoherent_paper(self):
        original = (FIX/"alberta/paper.csv").read_text()
        variants = [
            original.replace("C,1,2,V","C,1,2,V4").replace("C,1,3,V","C,1,3,V4"),
            original.replace("C,2,1,4","C,2,1,V4"),
            original.replace("C,1,2,V","C,1,2,V1"),
            original.replace("C,2,1,4","C,2,1,D5"),
            original.replace("C,2,1,4","C,2,1,D3").replace("C,5,4,V",""),
        ]
        for i, content in enumerate(variants):
            p = self.work/"paper.csv"
            p.write_text(content)
            out = self.check(paper=p,expect=2,label=str(i))
            self.assertFalse(records(out/"comparison.csv"))
            self.assertFalse(records(out/"seeds.csv"))
        out = self.check(bouts=FIX/"errors/missing.csv", paper=FIX/"alberta/paper.csv", expect=2)
        self.assertFalse(records(out/"comparison.csv"))

    def test_one_touch_difference_shows_two_ledgers_without_overruling(self):
        out = self.check(bouts=FIX/"errors/one_touch.csv",paper=FIX/"alberta/paper.csv",expect=2)
        r = {r["affected_id"]:r for r in records(out/"comparison.csv")}["C2"]
        self.assertEqual((r["bout_TS"],r["paper_TS"],r["bout_IND"],r["paper_IND"]),("7","10","-10","-7"))
        self.assertFalse(records(out/"seeds.csv"))

    def test_budapest_world_cup_against_seven_published_totals_and_places(self):
        out = self.check("budapest-2025")
        official = {r["seat"]:r for r in records(FIX/"budapest-2025/published.csv")}
        rows = records(out/"seeds.csv")
        self.assertEqual(len(rows),7)
        for r in rows:
            o = official[r["seat"]]
            self.assertEqual((r["IND"],r["TS"],r["rank_from"]), (o["IND"],o["HS"],o["place"]))
            self.assertEqual(f'{int(r["V"])/int(r["M"]):.3f}',o["V/M"])
            if r["seat"] in ("1","2"):
                self.assertEqual((r["rank_from"],r["rank_to"],r["status"]),("2","3","待抽签"))
        self.assertEqual(len(records(out/"cells.csv")),42)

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
