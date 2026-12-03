from pathlib import Path
import unittest

from model import Room


class RecoveryGraphTests(unittest.TestCase):
    def test_existential_coverage_and_two_offline_witnesses(self):
        self.assertTrue(Path(__file__).with_name("reachability.py").exists(),"缺少恢复可达性检查")
        from reachability import analyze
        result=analyze()
        self.assertEqual(result["states"],result["recovery"]["can_finish"])
        self.assertEqual(0,result["recovery"]["without_path"])
        self.assertGreater(result["recovery"]["max_min_steps"],0)
        for p in ("A","B"):
            cut=result["permanent_coordinator_failure"][p]
            self.assertGreater(cut["blocked"],0)
            self.assertGreater(cut["can_finish_locally"],0)
        for name,w in result["witnesses"].items():
            r=Room("M",["A","B"])
            for command in w["prefix"]:
                r.step(command)
            self.assertFalse(r.nodes["C"].up)
            self.assertEqual("PREPARED",r.nodes["A"].phase)
            for command in w["suffix"]:
                r.step(command)
            self.assertEqual("COMMIT",r.nodes["A"].phase)
            if name=="in_flight":
                self.assertFalse(r.nodes["C"].up)
            else:
                self.assertTrue(r.nodes["C"].up)
                self.assertEqual([],r.net)

    def test_refuses_global_claim_on_a_truncated_search(self):
        self.assertTrue(Path(__file__).with_name("reachability.py").exists())
        from reachability import analyze
        self.assertEqual("INCOMPLETE",analyze(3)["result"])
