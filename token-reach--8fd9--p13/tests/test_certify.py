import json
import tempfile
import unittest
from pathlib import Path

from test_workflow import ROOT, cli
from tokenreach.model import Net
from tokenreach.replay import simulate
from tokenreach.search import explore


class ShortestAudit(unittest.TestCase):
    def test_detour_two_steps_four_steps_and_budget(self):
        model = json.loads((ROOT / "examples/locks.json").read_text())
        target = {"a_wait": 1, "b_wait": 1}
        report = explore(Net.load(model), target=target)
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            path = Path(tmp, "report.json")
            for kind in ["target", "deadlock"]:
                path.write_text(json.dumps(report))
                cmd = cli("replay", path, "--kind", kind, "--shortest")
                self.assertEqual(cmd.returncode, 0, cmd.stderr)
                self.assertIn("已证最短", cmd.stdout)
                limited = cli("replay", path, "--kind", kind, "--shortest", "--max-states", 1)
                self.assertEqual(limited.returncode, 3)
                self.assertIn("最短性未知", limited.stdout)
                steps = ["a_get_x", "a_finish", "a_get_x", "b_get_y"]
                report[kind]["witness"] = {"steps": steps, "markings": simulate(model, steps)[0]}
                path.write_text(json.dumps(report))
                replay = cli("replay", path, "--kind", kind)
                self.assertEqual(replay.returncode, 0)
                self.assertIn("路径与终态", replay.stdout)
                rejected = cli("replay", path, "--kind", kind, "--shortest")
                self.assertEqual(rejected.returncode, 2)
                self.assertIn("更短见证 2 步", rejected.stdout)
                self.assertIn("b_get_y", rejected.stdout)

    def test_zero_step_target_at_minimum_budget(self):
        model = {"places":["p"], "initial":{}, "transitions":[]}
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            path = Path(tmp, "report.json")
            path.write_text(json.dumps(explore(Net.load(model), target={})))
            cmd = cli("replay", path, "--kind", "target", "--shortest", "--max-states", 1)
            self.assertEqual(cmd.returncode, 0, cmd.stderr)
            self.assertIn("已证最短", cmd.stdout)
