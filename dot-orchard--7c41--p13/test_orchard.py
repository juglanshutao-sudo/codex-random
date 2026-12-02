import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent


class OrchardCLI(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)
        self.store = self.folder / "store.json"

    def run_scene(self, lines, ok=True):
        scenario = self.folder / "commands.orchard"
        scenario.write_text(lines, encoding="utf-8")
        result = subprocess.run(
            [sys.executable, str(ROOT / "orchard.py"), "run", str(scenario),
             "--store", str(self.store), "--json"],
            capture_output=True, text=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        self.assertEqual(result.returncode, 0 if ok else 2, result.stderr)
        if ok:
            return json.loads(result.stdout)
        self.assertNotIn("Traceback", result.stderr)
        return result.stderr

    def test_duplicate_delivery_after_restart_and_convergence(self):
        self.run_scene((ROOT / "examples/partition.orchard").read_text())
        data = self.run_scene((ROOT / "examples/reunion.orchard").read_text())
        states = data["state"]["replicas"]
        self.assertEqual(states["west"]["state"], states["east"]["state"])
        self.assertEqual(states["west"]["state"], states["hill"]["state"])
        self.assertEqual(states["west"]["state"]["live"], {"梨": [["east", 2]]})
        self.assertEqual(states["west"]["state"]["clock"], {"east": 2, "west": 1})

    def test_parked_replica_cannot_mutate_and_failed_batch_rolls_back(self):
        self.run_scene("replicas a b\nadd a fruit\ncheckpoint a")
        before = self.store.read_bytes()
        self.assertIn("parked", self.run_scene("add b staged\nadd a surprise", False))
        self.assertEqual(self.store.read_bytes(), before)
        self.run_scene("restore a\nadd a fruit\nsend a packet\ndeliver packet b\nconverged")
        self.assertEqual(json.loads(self.store.read_bytes())["replicas"]["a"]["state"]["clock"]["a"], 2)

    def test_assertion_checks_clock_and_rejects_a_visible_only_match(self):
        self.run_scene("replicas a b\nadd a fruit\nremove a fruit\nexpect a\nexpect b")
        self.assertIn("converged", self.run_scene("converged", False))
        self.run_scene("send a p\ndeliver p b\nconverged")

    def test_message_is_immutable_and_send_name_is_unique(self):
        self.run_scene("replicas a b\nadd a x\nsend a p\nremove a x\ndeliver p b\nexpect b x")
        self.assertIn("exists", self.run_scene("send b p", False))

    def test_corrupt_checkpoint_rejected_before_writes(self):
        self.run_scene("replicas a b\nadd a fruit\nsend a keep")
        raw = json.loads(self.store.read_bytes())
        raw["replicas"]["a"]["state"] = {"clock": {}, "live": {}}
        self.store.write_text(json.dumps(raw))
        self.assertIn("counter", self.run_scene("add a pear", False))
        raw["replicas"]["a"]["state"] = {"clock": {"a": 2}, "live": {"fruit": [["a", 3]]}}
        self.store.write_text(json.dumps(raw))
        self.assertIn("clock", self.run_scene("add a pear", False))

    def test_repeated_add_compacts_and_quoted_names_work(self):
        self.run_scene('replicas a b\nadd a "sour cherry"\nsend a old\nadd a "sour cherry"\n'
                       'send a latest\ndeliver latest b\ndeliver old b\nconverged\nexpect b "sour cherry"')
        state = json.loads(self.store.read_bytes())["replicas"]["b"]["state"]
        self.assertEqual(state["live"], {"sour cherry": [["a", 2]]})

    def test_two_processes_do_not_lose_local_births(self):
        self.run_scene("replicas a b")
        processes = []
        for key in ("plum", "peach"):
            scene = self.folder / key
            scene.write_text("add a " + key)
            processes.append(subprocess.Popen([sys.executable, str(ROOT / "orchard.py"),
                                              "run", str(scene), "--store", str(self.store)],
                                             stdout=subprocess.PIPE, stderr=subprocess.PIPE))
        for proc in processes:
            stdout, stderr = proc.communicate(timeout=10)
            self.assertEqual(proc.returncode, 0, (stdout, stderr))
        self.run_scene("expect a plum peach")
        state = json.loads(self.store.read_bytes())["replicas"]["a"]["state"]
        self.assertEqual(state["clock"], {"a": 2})

    def test_three_way_concurrent_adds_and_observed_remove(self):
        self.run_scene("replicas a b c\nadd a x\nadd b x\nadd c x\nsend a pa\nsend b pb\n"
                       "send c pc\ndeliver pb a\nremove a x\nsend a del\ndeliver del c\n"
                       "deliver pa c\ndeliver pb c\nsend c fresh\ndeliver fresh a\n"
                       "deliver fresh b\nconverged\nexpect c x")
        self.assertEqual(json.loads(self.store.read_bytes())["replicas"]["c"]["state"]["live"], {"x": [["c", 1]]})

    def test_tombstone_oracle(self):
        from oracle import simulate
        for seed in range(4):
            simulate(seed, 100)


if __name__ == "__main__":
    unittest.main()
