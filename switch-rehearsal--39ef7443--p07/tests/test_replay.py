import copy
import json
import unittest
from pathlib import Path
from replay import InputError, board_data, compare, read_json, replay, settings, trial_log

ROOT = Path(__file__).resolve().parents[1] / "examples"


class ReplayTest(unittest.TestCase):
    def setUp(self):
        self.board = read_json(ROOT / "pause.obf")
        self.grid, _ = board_data(self.board)
        self.cfg = settings(dict(read_json(ROOT / "600.json"), period_ms=100, debounce_ms=20))

    def run_case(self, pp, end=500, **change):
        return replay(self.grid, {"id":"t", "end_ms":end, "presses_ms":pp},
                      dict(self.cfg, **change), [10000])

    def test_exact_edges_and_debounce(self):
        c = self.run_case([100,110,200])
        self.assertEqual(c["selection"], {"row":2, "col":2, "button":"help"})
        self.assertEqual([e["action"] for e in c["events"]], ["lock_row","debounced","select"])
        self.assertEqual(self.run_case([100,110,200], period_ms=150)["selection"]["button"], "again")

    def test_boundaries_exhaustive(self):
        # Separate quotient oracle checks every ms around two row ticks and
        # several cell ticks, including wraparound, without using the FSM clock.
        for lock in range(201):
            row = [x for x in self.grid[(lock // 100) % 2] if x]
            for delay in [0,1,99,100,101,199,200,201,299,300]:
                out = self.run_case([lock, lock+delay], end=lock+delay, debounce_ms=0)
                self.assertEqual(out["selection"]["button"], row[(delay // 100) % len(row)])

    def test_timeout_on_boundary(self):
        c = self.run_case([200], cycles=1)
        self.assertEqual((c["outcome"], c["events"][0]["action"]), ("timeout","after_terminal"))
        self.assertEqual(self.run_case([199], end=200, cycles=1)["outcome"], "unfinished")

    def test_cell_timeout(self):
        c = self.run_case([50,250], cycles=1)
        self.assertEqual(c["terminal_ms"], 250)
        self.assertEqual(c["events"][-1]["phase"], "timeout")

    def test_idle_first_extra_and_blank(self):
        c = self.run_case([50,150,290], initiation="press", first_extra_ms=40, blanks="include")
        self.assertEqual(c["outcome"], "blank")
        self.assertEqual(c["selection"]["col"], 2)
        self.assertEqual(c["events"][0]["action"], "start")

    def test_empty_row_and_hidden(self):
        self.board["buttons"][0]["hidden"] = self.board["buttons"][1]["hidden"] = True
        self.grid, _ = board_data(self.board)
        self.assertEqual(self.run_case([0,20], blanks="include")["selection"]["row"], 2)

    def test_observed_omission_vs_null(self):
        log = read_json(ROOT / "log.json")
        report = compare(self.board, log, [self.cfg, read_json(ROOT / "850.json")])
        cases = report["simulated_runs"][0]["trials"]
        self.assertIs(cases[2]["matches_logged_output"], True)
        self.assertIsNone(cases[3]["matches_logged_output"])

    def test_irrelevant_metadata(self):
        log = read_json(ROOT / "log.json")
        cfgs = [self.cfg, read_json(ROOT / "850.json")]
        a = compare(self.board, log, cfgs)
        self.board["buttons"][0].update(label="x", ext_weight=500)
        b = compare(self.board, log, cfgs)
        self.assertEqual(a["simulated_runs"], b["simulated_runs"])

    def test_invalid_inputs(self):
        for bad in [0, True, 1.5, "100"]:
            with self.assertRaises(InputError):
                settings(dict(self.cfg, period_ms=bad))
        log = read_json(ROOT / "log.json")
        for bad in [[9,3], [False], [2000], ["1"]]:
            t = copy.deepcopy(log)
            t["trials"][0]["presses_ms"] = bad
            with self.assertRaises(InputError):
                trial_log(t, self.grid)
        self.board["grid"]["order"][0][0] = "missing"
        with self.assertRaises(InputError):
            board_data(self.board)


if __name__ == "__main__":
    unittest.main()
