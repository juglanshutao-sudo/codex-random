import json
import unittest

from test_almanac import cli


class SourceTests(unittest.TestCase):
    def test_civil_rule_sources_survive_conflict(self):
        args = ("examples/leap-conflict.json", "--from", "2024-02-01", "--to", "2024-03-31")
        text = cli(*args)
        machine = cli(*args, "--json")
        self.assertEqual((text.returncode, machine.returncode), (0, 0))
        for part in ["2024-02-29", "2024-03-01", "epoch", "余数为 1"]:
            self.assertIn(part, text.stdout)
        out = json.loads(machine.stdout)
        self.assertEqual(out["epoch"], "2024-03-01")
        for key, at, day in [("left", "2024-02-29", "-1"), ("right", "2024-03-01", "0")]:
            self.assertEqual(out["witness"][key]["at"], at)
            self.assertEqual(out["witness"][key]["day"], day)

    def test_verbatim_string_phase(self):
        raw = '{"rules":[{"name":"A","at":"+0003","every":6},{"name":"B","at":2,"every":2}]}'
        proc = cli("-", "--from", "0", "--to", "2", "--json", data=raw)
        self.assertEqual(proc.returncode, 0)
        w = json.loads(proc.stdout)["witness"]
        self.assertEqual(w["left"]["at"], "+0003")
        self.assertEqual(w["right"]["at"], "2")
