import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import score_tie as st


def run(*args):
    return subprocess.run([sys.executable, "-B", str(ROOT / "score_tie.py"), *map(str, args)],
                          capture_output=True, text=True)


class AuditTests(unittest.TestCase):
    def test_real_standings_all_8(self):
        result = run(ROOT / "examples/sepadu.csv", "--rounds", 3, "--order", "BH", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        p = {x["player"]: x for x in json.loads(result.stdout)["standings"]}
        published = [(2,3), (1,6), (2,5), (2,5), (1,2), (0,5), (1,6), (3,4)]
        for i, pair in enumerate(published, 1):
            self.assertEqual((p[f"S{i}"]["points"], p[f"S{i}"]["BH"]), pair)
        self.assertEqual([p[x]["rank"] for x in ("S3","S4","S1")], [2,2,4])

    def test_2026_both_caps(self):
        result = run(ROOT / "examples/arbiter.json", "--json")
        p = {x["player"]: x for x in json.loads(result.stdout)["standings"]}
        self.assertEqual([r["BH"] for r in p["A"]["rounds"]], [1.5, 1, 1.5])
        self.assertEqual((p["A"]["BH"], p["A"]["SB"]), (4,4))
        self.assertEqual(p["C"]["adjusted_zero_bye_rounds"], [3])
        self.assertEqual((p["F"]["BH"], p["F"]["SB"]), (2,1.75))
        for player in p.values():
            for k in ["BH","SB"]:
                self.assertEqual(player[k], sum(r[k] for r in player["rounds"]))

    def test_requested_then_forfeit_win_or_loss(self):
        # Identical raw zero bye in R1; only B is available later.
        rows = [dict(round=1, white=p, black="", result="ZPB") for p in ("A","B")]
        rows.append(dict(round=2, white="A", black="B", result="-+"))
        cards = st.build_cards(2, {"A","B"}, rows[::-1])
        p = {r["player"]:r for r in st.audit(2, cards, ["BH"])["standings"]}
        self.assertEqual((p["A"]["adjusted"],p["B"]["adjusted"]), (.5,1))
        self.assertEqual(p["B"]["rounds"][1]["BH"], .5)
        self.assertEqual(p["A"]["rounds"][1]["BH"], 0)

    def test_other_unplayed_results(self):
        rows = [dict(round=n, white="A",black="",result=k) for n,k in enumerate(["HPB","FPB"],1)]
        p = st.audit(2, st.build_cards(2,None,rows), ["BH"])["standings"][0]
        self.assertEqual((p["points"],p["adjusted"],p["BH"],p["SB"]), (1.5,1.5,2,1.5))
        rows = [dict(round=1,white="A",black="B",result="--")]
        p = st.audit(1,st.build_cards(1,None,rows),["SB"])["standings"]
        self.assertEqual([r["rank"] for r in p], [1,1])
        self.assertEqual([r["rounds"][0]["basis"].split()[0] for r in p], ["16.4.1"]*2)

    def test_csv_and_json_and_order(self):
        case = json.loads((ROOT / "examples/arbiter.json").read_text())
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as dest:
            path = Path(dest)/"ledger.csv"
            with path.open("w",newline="") as f:
                w = csv.DictWriter(f, fieldnames=["round","white","black","result"])
                w.writeheader()
                w.writerows(reversed(case["games"]))
            csv_report = run(path,"--rounds",3,"--order","SB,BH","--json")
            json_report = run(ROOT / "examples/arbiter.json","--order","SB,BH","--json")
            self.assertEqual(csv_report.returncode,0,csv_report.stderr)
            self.assertEqual(csv_report.stdout,json_report.stdout)
        result = run(ROOT/"examples/sepadu.csv","--rounds",3,"--detail","S3")
        self.assertIn("S4 / S3  SB",result.stdout)
        self.assertIn("R3 vs S8",result.stdout)

    def test_invalid_rows(self):
        game = dict(round=1,white="A",black="B",result="1-0")
        cases = [
            ([game,game],1,{"A","B"},"already entered"),
            ([game],1,{"C","B"},"unknown player"),
            ([game],2,{"A","B"},"missing round 2"),
            ([dict(game,black="A")],1,None,"self-pairing"),
            ([dict(game,result="PAB")],1,None,"empty black"),
            ([dict(game,result="1:0")],1,None,"unknown result"),
            ([dict(game,round=2)],1,None,"exceeds"),
            ([dict(game,round=False)],1,None,"round number"),
            ([dict(game,white="A\nB")],1,None,"printable"),
            ([dict(game,extra=1)],1,None,"exactly"),
            ([],1,None,"empty tournament"),
        ]
        for rows, rounds, roster, message in cases:
            with self.subTest(message=message), self.assertRaisesRegex(st.InputError,message):
                st.build_cards(rounds,roster,rows)

    def test_cli_errors(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as dest:
            path = Path(dest)/"bad.json"
            path.write_text('{"rounds":2,"rounds":3}')
            result = run(path)
            self.assertEqual(result.returncode,2)
            self.assertIn("duplicate JSON",result.stderr)
            self.assertFalse(result.stdout)
        for args in [(ROOT/"examples/sepadu.csv",),
                     (ROOT/"examples/arbiter.json","--rounds",4),
                     (ROOT/"examples/arbiter.json","--detail","absent")]:
            with self.subTest(args=args):
                result = run(*args)
                self.assertEqual(result.returncode,2)
                self.assertFalse(result.stdout)

    def test_ticket_preserves_seat_and_personal_outcome(self):
        path = ROOT / "examples/arbiter.json"
        report = run(path, "--json")
        self.assertEqual(report.returncode, 0, report.stderr)
        cards = {p["player"]: p["rounds"] for p in json.loads(report.stdout)["standings"]}
        cases = [
            ("C", 2, "black", "forfeit loss", "+-"),
            ("F", 2, "black", "win", "0-1"),
            ("E", 1, "white", "draw", "1/2-1/2"),
            ("F", 1, "black", "draw", "1/2-1/2"),
            ("A", 3, None, "pairing bye", "PAB"),
        ]
        for player, number, color, outcome, result in cases:
            with self.subTest(player=player, round=number):
                game = cards[player][number - 1]
                self.assertEqual((game["color"], game["outcome"], game["result"]), (color, outcome, result))
                detail = run(path, "--detail", player)
                line = next(s for s in detail.stdout.splitlines() if s.startswith(f"R{number} "))
                self.assertIn(f"{color or 'no color'} / {outcome}", line)
                self.assertIn(f"ledger={result}", line)

    def test_compare_published_all(self):
        result = run(ROOT / "examples/sepadu.csv", "--rounds", 3, "--order", "BH",
                     "--compare", ROOT / "examples/sepadu-published.csv", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        comp = json.loads(result.stdout)["comparison"]
        self.assertEqual((comp["matched_cells"], comp["mismatched_cells"], comp["differences"]), (16, 0, []))

    def test_compare_discrepancies_and_roster(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as loc:
            path = Path(loc) / "posted.csv"
            path.write_text("player,rank,points,BH,SB\nA,2,2,3.5,3\nG,1,3,4,4\n")
            result = run(ROOT / "examples/arbiter.json", "--compare", path, "--json")
            self.assertEqual(result.returncode, 1, result.stderr)
            c = json.loads(result.stdout)["comparison"]
            self.assertEqual(c["missing_from_ledger"], ["G"])
            self.assertEqual(c["missing_from_published"], list("BCDEF"))
            self.assertEqual(c["mismatched_cells"], 4)
            d = {x["field"]:x for x in c["differences"]}
            self.assertIn("R2=1",d["BH"]["explanation"])
            self.assertIn("1 × 1.5",d["SB"]["explanation"])
            self.assertEqual(d["BH"]["calculated"], 4)
            self.assertEqual(d["BH"]["published"], "3.5")
            self.assertIn("points > BH > SB",d["rank"]["explanation"])
            self.assertIn("R2=1", d["points"]["explanation"])
            text_report = run(ROOT / "examples/arbiter.json", "--compare", path)
            self.assertEqual(text_report.returncode, 1)
            self.assertIn("missing from ledger: G", text_report.stdout)
            self.assertIn("A BH: published 3.5, calculated 4", text_report.stdout)

    def test_compare_invalid_publications(self):
        for data in ["player\nA\n", "player,BH,BH\nA,1,1\n", "player,GP\nA,1\n",
                     "player,BH\nA,NaN\n","player,BH\nA,0\nA,0\n",
                     "player,rank\nA,1.5\n","player,BH\nA,\n","player,BH\n"]:
            with self.subTest(data=data), tempfile.TemporaryDirectory(dir=ROOT/"tests") as loc:
                path = Path(loc) / "table.csv"
                path.write_text(data)
                result = run(ROOT/"examples/arbiter.json","--compare", path)
                self.assertEqual(result.returncode,2)
                self.assertFalse(result.stdout)
                self.assertIn("published",result.stderr)
