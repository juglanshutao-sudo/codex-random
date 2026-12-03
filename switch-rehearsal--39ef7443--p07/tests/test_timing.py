import copy
import unittest
from pathlib import Path

from replay import InputError, analyze_timing, compare, read_json

EX = Path(__file__).resolve().parents[1] / "examples"


class SensitivityTest(unittest.TestCase):
    def setUp(self):
        self.board = read_json(EX / "pause.obf")
        self.log = read_json(EX / "log.json")
        self.configs = [read_json(EX / p) for p in ("600.json", "850.json")]

    def test_hand_timed_nearest_and_bounds(self):
        report = compare(self.board, self.log, self.configs)
        a, b = analyze_timing(report, "edge", 25)["runs"]
        self.assertEqual([x["alternatives_checked"] for x in a["presses"]], [45,45,50])
        self.assertEqual([x["different_selection_count"] for x in a["presses"]], [45,0,25])
        self.assertEqual([x["different_selection_count"] for x in b["presses"]], [0,0,0])
        first = a["presses"][0]["nearest_change"]
        self.assertEqual((first["earlier"]["at_ms"], first["earlier"]["selection"]["button"]),(599,"water"))
        self.assertEqual((first["later"]["at_ms"], first["later"]["selection"]["button"]),(601,"stop"))
        self.assertEqual(a["presses"][2]["nearest_change"]["earlier"]["at_ms"],1199)
        self.assertIs(report["logged_inputs"],self.log)
        self.assertEqual(self.log["trials"][0]["presses_ms"],[600,620,1200])

    def test_every_witness_replays_through_full_comparison(self):
        # Change a single timestamp in a fresh external-log object, then replay
        # via the ordinary API. Includes terminal and initiation transitions.
        self.configs[1] = read_json(EX / "manual.json")
        report = compare(self.board, self.log, self.configs)
        for idx in range(len(self.log["trials"])):
            trial_id = self.log["trials"][idx]["id"]
            for cfg_idx, run in enumerate(analyze_timing(report, trial_id, 75)["runs"]):
                for item in run["presses"]:
                    for witness in item["nearest_change"].values():
                        log = copy.deepcopy(self.log)
                        pp = log["trials"][idx]["presses_ms"]
                        self.assertEqual(sum(a != b for a,b in zip(pp,witness["presses_ms"])), 1)
                        log["trials"][idx]["presses_ms"] = witness["presses_ms"]
                        case = compare(self.board,log,self.configs)["simulated_runs"][cfg_idx]["trials"][idx]
                        self.assertEqual(case["selection"], witness["selection"])
                        self.assertEqual(case["terminal_ms"], witness["terminal_ms"])
                        self.assertNotEqual(case["selection"], run["baseline_selection"])

    def test_adjacent_timestamps_and_end_clip(self):
        self.log["trials"] = [{"id":"t","end_ms":0,"presses_ms":[0,0]}]
        report = compare(self.board,self.log,self.configs)
        for run in analyze_timing(report,"t",100)["runs"]:
            for item in run["presses"]:
                self.assertEqual((item["alternatives_checked"],item["range_ms"]), (0,[0,0]))
        for name,radius in (("missing",1),("t",0),("t",101),("t",True)):
            with self.assertRaises(InputError):
                analyze_timing(report,name,radius)

    def test_duplicate_button_positions_count_as_distinct(self):
        self.log["trials"] = self.log["trials"][:1]
        self.board["grid"]["order"][1][0] = "help"
        report = compare(self.board,self.log,self.configs)
        run = analyze_timing(report,"edge",1)["runs"][0]
        earlier = run["presses"][2]["nearest_change"]["earlier"]["selection"]
        self.assertEqual((earlier["button"],earlier["col"]),("help",1))
        self.assertEqual((run["baseline_selection"]["button"],run["baseline_selection"]["col"]),("help",2))
