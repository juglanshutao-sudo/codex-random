import csv
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evidence.v0_oracle import enumerate_best

EVENT = ROOT / "examples" / "club-night"


class Workflow(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tmp = Path(temp.name)
        self.event = self.tmp / "event"
        shutil.copytree(EVENT, self.event)
        self.out = self.tmp / "reports"

    def cli(self, *args):
        return subprocess.run([sys.executable, "-B", str(ROOT / "punch_desk.py"), *map(str,args)],
                              capture_output=True, text=True)

    def reports(self, *args):
        proc = self.cli("score", self.event, "--out", self.out, *args)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads((self.out / "audit.json").read_text())["runners"]

    def test_event(self):
        records = {r["bib"]: r for r in self.reports()}
        loop = records["001"]
        self.assertEqual((loop["status"],loop["alignment_count"]), ("MissingPunch",9))
        self.assertEqual([c["raw_position"] for c in loop["controls"]], [1,4,5,None,None])
        ada = records["002"]
        self.assertEqual([c["leg_s"] for c in ada["controls"]] + [ada["finish_leg_s"]], [90,50,120,40])
        self.assertEqual([(x["position"],x["code"]) for x in ada["extras"]], [(2,"65")])
        self.assertEqual([records[b]["rank"] for b in ("002","003","004")], [1,1,3])
        self.assertEqual([c["leg_s"] for c in records["004"]["controls"]], [80,None,None])
        self.assertEqual(records["004"]["controls"][1]["state"], "Untimed")
        self.assertEqual(records["005"]["controls"][1]["state"], "Missing")
        self.assertEqual(records["006"]["status"], "TimeReview")
        self.assertEqual(records["008"]["rank"], 1)
        with (self.out / "standings.csv").open() as f:
            self.assertEqual(len(list(csv.DictReader(f))), 4)
        self.assertIn("001", (self.out / "appeals.html").read_text())
        self.assertTrue((self.out / "splits.csv").is_file())

    def test_reclassification_keeps_original(self):
        rows = self.reports("--corrections", ROOT / "examples" / "corrections.csv")
        row = next(r for r in rows if r["bib"]=="007")
        self.assertEqual((row["registered_course"],row["course"],row["status"],row["rank"]),
                         ("Short","Intro","OK",1))
        self.assertIn("Signed",row["reason"])
        self.assertEqual((self.event / "runners.csv").read_bytes(), (EVENT / "runners.csv").read_bytes())

    def test_header_map(self):
        file = self.event / "punches.csv"
        file.write_text(file.read_text().replace("bib,position,code,time", "ChipOwner,PunchNo,Control,ReadTime"))
        rows = self.reports("--mapping", ROOT / "examples" / "column-map.json")
        self.assertEqual(len(rows),8)

    def test_unknown_bib_fails_cleanly(self):
        with (self.event / "punches.csv").open("a") as f:
            f.write("oops,1,31,20\n")
        result = self.cli("score", self.event, "--out", self.out)
        self.assertEqual(result.returncode,2)
        self.assertIn("oops",result.stderr)
        self.assertFalse(self.out.exists())

    def test_card_entrypoint(self):
        result = self.cli("card", self.event, "--bib", "001")
        self.assertEqual(result.returncode,0, result.stderr)
        for word in ["MissingPunch", "9", "33", "001", "Additional"]:
            self.assertIn(word,result.stdout)

    def test_guard_existing_output(self):
        self.out.mkdir()
        (self.out / "keep").write_text("yes")
        result = self.cli("score", self.event, "--out", self.out)
        self.assertEqual(result.returncode,2)
        self.assertEqual((self.out / "keep").read_text(),"yes")

    def test_clock_reversal_requires_review(self):
        f = self.event / "punches.csv"
        f.write_text(f.read_text().replace("002,2,65,64910","002,2,65,64870"))
        row = next(r for r in self.reports() if r["bib"]=="002")
        self.assertEqual(row["status"], "TimeReview")
        self.assertIsNone(row["rank"])


class Alignment(unittest.TestCase):
    def test_review_options_against_exact_enumeration(self):
        import scoring
        sequences = [p for size in range(4) for p in product("AB", repeat=size)]
        for route in sequences:
            for card in sequences:
                choices = enumerate_best(route, card)
                self.assertTrue(hasattr(scoring, "review_options"), "missing review of alternative correspondences")
                options = scoring.review_options(route, card)
                for i, (indexes, can_skip) in enumerate(options):
                    self.assertEqual(indexes, sorted({j for solution in choices for k, j in solution if k == i}))
                    self.assertEqual(can_skip, any(i not in dict(solution) for solution in choices))

    def test_against_exhaustive_oracle(self):
        from scoring import align
        sequences = [p for size in range(5) for p in product("AB", repeat=size)]
        for route in sequences:
            for card in sequences:
                choices = enumerate_best(route, card)
                best,count = align(route,card)
                self.assertEqual((tuple(best),count),(choices[0],len(choices)), (route,card))


if __name__=="__main__":
    unittest.main()
