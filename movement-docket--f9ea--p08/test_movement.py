import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
EX = HERE / "examples"


def call(*args):
    return subprocess.run([sys.executable, str(HERE / "movement.py"), *map(str, args)],
                          capture_output=True, encoding="utf8")


class MovementUse(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dir = Path(self.temp.name)
        self.config = json.loads((EX / "howell.json").read_text())
        self.rows = list(csv.DictReader((EX / "howell.csv").read_text().splitlines()))

    def run_cli(self, cmd="audit", *options):
        plan = self.dir / "movement.json"
        plan.write_text(json.dumps(self.config))
        data = self.dir / "seats.csv"
        with data.open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=["round", "table", "ns", "ew", "boards", "copy"])
            writer.writeheader()
            writer.writerows(self.rows)
        return call(cmd, plan, data, *options)

    def report(self, status=0):
        res = self.run_cli("audit", "--format", "json")
        self.assertEqual(res.returncode, status, res.stderr + res.stdout[:1200])
        return json.loads(res.stdout)

    def test_published_howell(self):
        result = self.report()
        self.assertEqual(result["errors"], 0)
        self.assertEqual([f["code"] for f in result["findings"]], ["relay"])
        self.assertEqual(result["pairs"]["1"]["seen"], list(range(1, 26)))
        self.assertEqual(len(result["rounds"]), 5)

    def test_wrong_packet_locates_replay_missing_and_physical_clash(self):
        self.rows[4]["boards"] = "6-10"
        findings = self.report(1)["findings"]
        by_code = {f["code"]: f for f in findings}
        self.assertTrue({"repeat-board", "missed-board", "board-collision"} <= by_code.keys())
        clashes = [f for f in findings if f["code"] == "board-collision"]
        self.assertEqual(clashes[0]["boards"], [6, 7, 8, 9, 10])
        self.assertEqual({x["round"] for x in clashes[0]["sites"]}, {2})

    def test_copy_resolves_only_physical_clash(self):
        self.rows[4].update(boards="6-10", copy="blue")
        codes = {f["code"] for f in self.report(1)["findings"]}
        self.assertIn("repeat-board", codes)
        self.assertNotIn("board-collision", codes)

    def test_missing_row_and_simultaneous_seats(self):
        self.rows[0]["table"] = "2"
        self.rows[0]["ns"] = "2"
        codes = {f["code"] for f in self.report(1)["findings"]}
        self.assertTrue({"pair-collision", "table-collision", "missing-pair", "missing-table"} <= codes)

    def test_declared_byes(self):
        self.config["pairs"].remove("6")
        self.config["sitouts"] = {}
        for row in self.rows:
            if row["ns"] == "6":
                row["ns"] = ""
                self.config["sitouts"][row["round"]] = [row["ew"]]
        result = self.report()
        self.assertEqual(result["pairs"]["1"]["sitout_boards"], [1, 2, 3, 4, 5])
        self.assertEqual(len(result["pairs"]["1"]["seen"]), 20)
        self.config.pop("sitouts")
        self.assertIn("unexpected-sitout", {f["code"] for f in self.report(1)["findings"]})

    def test_permitted_rematch_only_on_named_rounds(self):
        self.config = dict(name="Teaching match", pairs=["A", "B"], tables=["1"],
                           boards="1-3", rounds=3,
                           rematches=[dict(pairs=["A","B"], rounds=[1,2])])
        self.rows = [dict(round=str(i), table="1", ns="B", ew="A", boards=str(i), copy="main") for i in range(1,4)]
        findings = self.report(1)["findings"]
        self.assertIn("repeat-opponent", [f["code"] for f in findings])

    def test_individual_route_readback(self):
        res = self.run_cli("cards", "--pair", "1", "--format", "csv")
        self.assertEqual(res.returncode, 0, res.stderr)
        rows = list(csv.DictReader(io.StringIO(res.stdout)))
        self.assertEqual([(r["table"], r["seat"], r["opponent"]) for r in rows],
                         [("1","EW","6"),("2","NS","3"),("3","NS","5"),("3","EW","2"),("2","EW","4")])
        text = self.run_cli("cards").stdout
        self.assertEqual(len(text.split("\f")), 6)

    def test_refuses_invalid_cards(self):
        self.rows[1]["ns"] = "1"
        res = self.run_cli("cards")
        self.assertEqual(res.returncode, 1)
        self.assertEqual(res.stdout, "")

    def test_invalid_config_and_csv(self):
        for bad in ("1-0", "0", "1,1", "", "1-99999999999"):
            with self.subTest(bad=bad):
                self.rows[0]["boards"] = bad
                res = self.run_cli()
                self.assertEqual(res.returncode, 2)
                self.assertIn("line 2", res.stderr)
                self.assertNotIn("Traceback", res.stderr)
