"""Regression and independent result checks for traceable rulings and portable copies."""
import copy
import csv
import io
import json
import subprocess
import sys
import unittest
from yardstick import ROOT, unpack_copy
from scoring import as_csv, as_text
from rulings import snapshot, source_id

DEMO_COPY = ROOT / "examples/dusk-ruled.yardstick.json"


def east(result):
    return next(r for r in result["rows"] if r["sail"] == "GBR 09")


class Rulings(unittest.TestCase):
    def setUp(self):
        self.bundle = json.loads(DEMO_COPY.read_text())
        self.event = self.bundle["rulings"][0]

    def test_ruling_reorders_fleet_and_preserves_both_observations(self):
        baseline = unpack_copy({**self.bundle, "rulings": []})
        ruled = unpack_copy(self.bundle)
        self.assertEqual((baseline["common"], baseline["scored"]), (3, 4))
        self.assertEqual((ruled["common"], ruled["scored"]), (8, 5))
        self.assertEqual([r["place"] for r in ruled["rows"][:5]], [1, 2, 2, 4, 5])
        self.assertEqual([r["corrected"] for r in ruled["rows"][:3]], ["1885", "4800", "4800"])
        self.assertEqual(len(east(ruled)["observations"]), 2)
        self.assertEqual(east(ruled)["ruling_state"], "applied")
        exported = next(r for r in csv.DictReader(io.StringIO(as_csv(ruled))) if r["sail"] == "GBR 09")
        self.assertEqual(json.loads(exported["rulings"]), [self.event])
        self.assertEqual(len(json.loads(exported["observations"])), 2)
        self.assertIn("Morgan Lee", as_text(ruled))

    def test_edit_rejected_record_is_stale_supersede_and_withdraw(self):
        self.bundle["sheets"]["finishes"] = self.bundle["sheets"]["finishes"].replace("00:18:15", "00:18:14")
        changed = unpack_copy(self.bundle)
        self.assertEqual((changed["scored"], east(changed)["ruling_state"]), (4, "stale"))
        newer = snapshot(east(changed)["observations"])
        event = {**self.event, "source_id": source_id(newer), "snapshot": newer, "selected": 8,
                 "reason": "Backup counter confirms record 8."}
        self.bundle["rulings"].append(event)
        ruled = unpack_copy(self.bundle)
        self.assertEqual((east(ruled)["corrected"], len(east(ruled)["rulings"])), ("1908", 2))
        self.assertEqual(self.event["snapshot"][1]["finish"], "2026-07-12T00:18:15Z")
        self.bundle["rulings"].append({**event, "selected": None, "reason": "Committee requests review."})
        result = unpack_copy(self.bundle)
        self.assertEqual((result["scored"], east(result)["ruling_state"]), (4, "withdrawn"))

    def test_unrelated_edit_and_moved_records(self):
        self.bundle["sheets"]["entries"] = self.bundle["sheets"]["entries"].replace("Paper Gull", "Paper Gull II")
        self.assertEqual(east(unpack_copy(self.bundle))["ruling_state"], "applied")
        lines = self.bundle["sheets"]["finishes"].splitlines()
        self.bundle["sheets"]["finishes"] = "\n".join([lines[0], lines[-1], *lines[1:-1]]) + "\n"
        self.assertEqual(east(unpack_copy(self.bundle))["ruling_state"], "stale")

    def test_stale_single_observation_can_be_released(self):
        self.bundle["sheets"]["finishes"] = self.bundle["sheets"]["finishes"].rsplit("GBR 09", 1)[0]
        r = east(unpack_copy(self.bundle))
        self.assertEqual(r["ruling_state"], "stale")
        self.bundle["rulings"].append({**self.event, "snapshot": snapshot(r["observations"]),
                                      "source_id": r["source_id"], "selected": None, "reason": "Replaced sheet checked."})
        r = east(unpack_copy(self.bundle))
        self.assertEqual((r["ruling_state"], r["place"]), ("withdrawn", 1))

    def test_malformed_decisions_fail_atomically(self):
        for patch in [{"source_id": "0"*64}, {"selected": 2}, {"selected": True}, {"officer": " "},
                      {"reason": ""}, {"recorded_at": "2026-02-31T01:00:00Z"},
                      {"sail": "GBR 24"}, {"snapshot": "no rows"}]:
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                unpack_copy({**self.bundle, "rulings": [{**self.event, **patch}]})
        bad = copy.deepcopy(self.event)
        bad["snapshot"][0]["laps"] = "100"
        with self.assertRaisesRegex(ValueError, "fingerprint"):
            unpack_copy({**self.bundle, "rulings": [bad]})

    def test_cli_replays_the_saved_race(self):
        text = subprocess.check_output([sys.executable, "-B", str(ROOT/"yardstick.py"),
                                        "replay", str(DEMO_COPY), "--format", "json"])
        self.assertEqual(json.loads(text), unpack_copy(self.bundle))


if __name__ == "__main__":
    unittest.main(verbosity=2)
