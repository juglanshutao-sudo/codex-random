import itertools
import json
from pathlib import Path
import subprocess
import sys
import unittest

from chorus import ProjectionError, project, replay


ROOT = Path(__file__).resolve().parent


def cli(protocol, sender, receiver, depth, *extra):
    return subprocess.run([sys.executable, "-B", str(ROOT / "witness.py"), str(ROOT / protocol),
                           sender, receiver, str(depth), *extra], capture_output=True, text=True)


class Search(unittest.TestCase):
    def test_shortest_witness_matches_exhaustive_replay(self):
        source = "examples/handoff.chor"
        machines = project((ROOT / source).read_text())
        call = cli(source, "Desk", "Courier", 2)
        self.assertTrue(call.stdout, "expected search result")
        found = json.loads(call.stdout)
        self.assertEqual(call.returncode, 0, call.stderr)
        self.assertEqual(found["status"], "found")
        self.assertEqual(found["length"], 4)
        seen = replay(machines, "\n".join(found["trace"]), prefix=True)
        self.assertEqual(seen["queues"]["Desk->Courier"], ["ticket", "route"])
        operations = ["Buyer ! Desk order", "Desk ? Buyer order",
                      "Desk ! Courier ticket", "Courier ? Desk ticket",
                      "Desk ! Courier route", "Courier ? Desk route"]
        goals = []
        for length in range(5):
            for word in itertools.product(operations, repeat=length):
                try:
                    reached = replay(machines, "\n".join(word), prefix=True)
                except ProjectionError:
                    continue
                if len(reached["queues"].get("Desk->Courier", [])) >= 2:
                    goals.append(list(word))
        self.assertEqual(goals, [found["trace"]])

    def test_acknowledgement_prevents_backlog(self):
        call = cli("examples/receipt-gate.chor", "Writer", "Reader", 2)
        self.assertEqual(call.returncode, 1, call.stderr)
        self.assertEqual(json.loads(call.stdout)["status"], "unreachable_within_capacity")

    def test_budget_is_inconclusive(self):
        call = cli("examples/handoff.chor", "Desk", "Courier", 2, "--max-configs", "2")
        self.assertEqual(call.returncode, 3)
        result = json.loads(call.stdout)
        self.assertEqual(result["status"], "budget_exhausted")
        self.assertEqual(result["discovered"], 2)

    def test_initial_goal_returns_empty_witness(self):
        call = cli("examples/handoff.chor", "Desk", "Courier", 0)
        self.assertTrue(call.stdout, "expected initial result")
        self.assertEqual(json.loads(call.stdout)["trace"], [])

    def test_trace_format_pipes_into_replay(self):
        source = "examples/handoff.chor"
        found = cli(source, "Desk", "Courier", 2, "--format", "trace")
        snapshot = replay(project((ROOT / source).read_text()), found.stdout, prefix=True)
        self.assertEqual(snapshot["queues"].get("Desk->Courier"), ["ticket", "route"])

    def test_capacity_must_cover_requested_depth(self):
        call = cli("examples/handoff.chor", "Desk", "Courier", 2, "--capacity", "1")
        self.assertEqual(call.returncode, 2)
        self.assertIn("capacity", call.stderr)
