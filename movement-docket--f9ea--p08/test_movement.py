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
        self.config["copies"] = {"main": "1-25", "blue": "6-10"}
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

    def test_declared_copy_inventory_checks_identity_and_board_range(self):
        self.config["copies"] = {"main": "1-25", "temp": "1-2"}
        self.rows[0]["copy"] = "typo"
        res = self.run_cli()
        self.assertEqual(res.returncode, 2)
        self.assertIn("line 2", res.stderr)
        self.assertIn("typo", res.stderr)
        self.rows[0]["copy"] = "temp"
        res = self.run_cli()
        self.assertEqual(res.returncode, 2)
        self.assertIn("3-5", res.stderr)

    def test_relay_requires_existing_copy_and_boards(self):
        self.config["copies"] = {"main": "1-24"}
        res = self.run_cli()
        self.assertEqual(res.returncode, 2)
        self.assertIn("relay", res.stderr)
        self.assertIn("25", res.stderr)

    def test_legacy_copy_mode_visible_in_audit(self):
        self.config.pop("copies", None)
        self.assertEqual(self.report()["copy_inventory"], "unchecked")

    def test_public_ebu_comparison_tracks_earlier_exposure_and_innocent_opponents(self):
        res = call("compare", EX/"ebu-relay.json", EX/"ebu-guide.csv", EX/"ebu-misplaced.csv", "--format", "json")
        self.assertEqual(res.returncode, 1, res.stderr)
        result = json.loads(res.stdout)
        self.assertEqual(len(result["changes"]), 1)
        change = result["changes"][0]
        self.assertEqual((change["round"], change["table"], change["fields"]), (2, "4", ["boards"]))
        self.assertEqual({(x["pair"], x["round"], x["table"], x["opponent"], tuple(x["boards"]))
                          for x in result["replay_risk"]},
                         {("4", 3, "4", "10", (16,17,18)), ("11", 6, "8", "8", (16,17,18))})
        self.assertEqual(result["observed"]["pairs"]["4"]["missing"], [13,14,15])

    def test_unchanged_compare_and_changed_orientation(self):
        res = call("compare", EX/"howell.json", EX/"howell.csv", EX/"howell.csv", "--format", "json")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(json.loads(res.stdout)["changes"], [])
        changed = self.dir/"arrow.csv"
        changed.write_text((EX/"howell.csv").read_text().replace("1,1,6,1,", "1,1,1,6,"))
        res = call("compare", EX/"howell.json", EX/"howell.csv", changed, "--format", "json")
        self.assertEqual(res.returncode, 1)
        report = json.loads(res.stdout)
        self.assertEqual(report["observed"]["errors"], 0)
        self.assertEqual(report["changes"][0]["fields"], ["ns","ew"])

    def test_compare_preserves_all_rows_in_duplicate_table(self):
        changed = self.dir/"collision.csv"
        changed.write_text((EX/"howell.csv").read_text().replace("1,2,5,2,", "1,1,5,2,"))
        res = call("compare", EX/"howell.json", EX/"howell.csv", changed, "--format", "json")
        self.assertEqual(res.returncode, 1)
        changes = json.loads(res.stdout)["changes"]
        self.assertEqual([len(c["observed"]) for c in changes], [2,0])

    def test_bad_reference_refused_and_relay_notice_prints(self):
        res = call("compare", EX/"howell.json", EX/"misdeal.csv", EX/"howell.csv")
        self.assertEqual(res.returncode, 2)
        self.assertIn("reference", res.stderr)
        card = self.run_cli("cards","--pair","1")
        self.assertIn("Share", card.stdout)

    def test_planned_rematch_is_information_with_fresh_deals(self):
        self.config = dict(name="Two-round lesson", pairs=["N", "E"], tables=["A"], rounds=2, boards="1-4",
                           copies={"main":"1-4"}, rematches=[dict(pairs=["E","N"], rounds=[1,2])])
        self.rows = [dict(round="1",table="A",ns="N",ew="E",boards="1-2",copy="main"),
                     dict(round="2",table="A",ns="E",ew="N",boards="3-4",copy="main")]
        self.assertEqual([f["code"] for f in self.report()["findings"]], ["rematch"])
        self.rows[1]["boards"] = "2-3"
        self.assertIn("repeat-board", {f["code"] for f in self.report(1)["findings"]})

    def test_partial_movement_and_record_order(self):
        self.config["rounds"] = 4
        self.config["targets"] = {pair: "1-20" for pair in self.config["pairs"]}
        self.config.pop("relays")
        self.rows = list(reversed(self.rows[:12]))
        self.assertEqual(self.report()["pairs"]["6"]["seen"], list(range(1,21)))
        res = self.run_cli("cards","--pair","1","--format","csv")
        self.assertEqual([r["round"] for r in csv.DictReader(io.StringIO(res.stdout))],list("1234"))
