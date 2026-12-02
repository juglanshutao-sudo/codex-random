"""Known-answer, compatibility and independent-oracle checks for V3."""
import copy
import json
from pathlib import Path
import unittest

from borrow_lens.explanations import shortest_future_use
from borrow_lens.interpreter import replay
from borrow_lens.model import InputError, parse
from borrow_lens.report import check
from path_oracle import audit_generated


ROOT = Path(__file__).resolve().parents[1]


def cfg(blocks):
    return parse("owner x\nowner y\nref r\nref s\ninput gate\nentry start\n" + blocks)


def source_example(name):
    return parse((ROOT / "examples" / f"{name}.own").read_text(), f"examples/{name}.own")


class WhyLiveKnownAnswers(unittest.TestCase):
    def test_loop_conflict_explains_the_shortest_path_to_next_use(self):
        source = (ROOT / "examples" / "loop_conflict.own").read_text()
        report = check(parse(source, "examples/loop_conflict.own"))
        explanation = report["static"]["diagnostics"][0].get("why_live")
        self.assertIsInstance(explanation, dict, "BL004 needs a separate why-live explanation")
        self.assertEqual(explanation["node_path"], [5, 6, 3])
        self.assertEqual(explanation["edge_count"], 2)
        self.assertEqual(explanation["target_use"]["span"]["line"], 12)
        self.assertEqual(explanation["kind"], "syntactic_cfg_future_use")
        self.assertFalse(explanation["execution_witness"])
        self.assertEqual(explanation["branch_feasibility"], "not_checked")

    def test_shorter_false_branch_wins_over_longer_true_branch(self):
        p = cfg("start:\nbranch gate ? longer : shorter\nlonger:\nuse x\njump next\n"
                "next:\nuse r\nreturn\nshorter:\nuse r\nreturn\n")
        self.assertEqual(shortest_future_use(p, 0, "r"), [0, 5])

    def test_equal_length_paths_have_stable_successor_order(self):
        p = cfg("start:\nbranch gate ? first : second\nfirst:\nuse r\nreturn\nsecond:\nuse r\nreturn\n")
        self.assertEqual(shortest_future_use(p, 0, "r"), [0, 1])

    def test_rebinding_stops_old_reference_but_other_reference_does_not(self):
        p = cfg("start:\nbranch gate ? replaced : retained\nreplaced:\nborrow r = &y\nuse r\nreturn\n"
                "retained:\nborrow s = &x\nuse r\nreturn\n")
        self.assertEqual(shortest_future_use(p, 0, "r"), [0, 4, 5])
        self.assertIsNone(shortest_future_use(p, 1, "r"))

    def test_use_write_drop_at_start_are_zero_edge_goals(self):
        for op in ("use", "write", "drop"):
            p = cfg(f"start:\n{op} r\nuse r\nreturn\n")
            with self.subTest(op=op):
                self.assertEqual(shortest_future_use(p, 0, "r"), [0])

    def test_no_use_cycle_and_unreachable_use_have_no_explanation(self):
        p = cfg("start:\njump repeat\nrepeat:\njump start\ndead:\nuse r\nreturn\n")
        self.assertIsNone(shortest_future_use(p, 0, "r"))
        p = cfg("start:\nreturn\ndead:\nuse r\nreturn\n")
        self.assertIsNone(shortest_future_use(p, 0, "r"))

    def test_constant_false_branch_is_syntax_not_execution(self):
        p = source_example("syntactic_future")
        result = check(p)
        explanation = result["static"]["diagnostics"][0]["why_live"]
        branch = [edge for edge in explanation["edges"] if edge["branch_condition"]]
        self.assertEqual([(e["branch_condition"], e["branch_value"]) for e in branch], [("take_use", True)])
        witness = result["concrete"]["witnesses"][0]
        self.assertFalse(witness["trace"][-1]["before"]["booleans"]["take_use"])
        self.assertEqual(witness["node_path"][-1], explanation["start_node"])
        self.assertNotIn(explanation["target_use"]["node"], witness["node_path"])
        self.assertFalse(explanation["execution_witness"])

    def test_may_only_explanation_does_not_create_a_witness(self):
        result = check(source_example("why_live_may"))
        self.assertEqual(result["status"], "static_may_only")
        self.assertTrue(result["concrete"]["complete"])
        self.assertEqual(result["concrete"]["witnesses"], [])
        explained = [d for d in result["static"]["diagnostics"] if "why_live" in d]
        self.assertEqual(len(explained), 1)
        self.assertEqual(explained[0]["classification"], "static_may")
        self.assertEqual(explained[0]["witness_ids"], [])
        self.assertFalse(explained[0]["why_live"]["execution_witness"])

    def test_lexical_conflict_has_binding_reason_not_invented_future_use(self):
        result = check(source_example("last_use"), mode="lexical")
        for diagnostic in result["static"]["diagnostics"]:
            explanation = diagnostic["why_live"]
            self.assertEqual(explanation["kind"], "lexical_binding")
            self.assertEqual(explanation["node_path"], [])
            self.assertIsNone(explanation["target_use"])

    def test_explanation_schema_cannot_be_replayed_as_a_witness(self):
        p = source_example("loop_conflict")
        explanation = check(p)["static"]["diagnostics"][0]["why_live"]
        with self.assertRaisesRegex(InputError, "not a borrow-lens-witness"):
            replay(p, explanation)

    def test_a_static_path_does_not_complete_budget_exhausted_execution(self):
        result = check(source_example("loop_conflict"), max_steps=1)
        self.assertEqual(result["status"], "inconclusive")
        self.assertFalse(result["concrete"]["complete"])
        self.assertEqual(result["concrete"]["witnesses"], [])
        self.assertEqual(result["static"]["diagnostics"][0]["why_live"]["node_path"], [5, 6, 3])

    def test_old_witness_and_ten_v1_semantic_snapshots_remain_valid(self):
        cases = [("last-use-nll", "last_use", {}), ("last-use-lexical", "last_use", {"mode": "lexical"}),
                 ("borrow-conflict", "borrow_conflict", {}), ("may-only", "may_only", {}),
                 ("loop-conflict", "loop_conflict", {}), ("safe-cycle", "safe_cycle", {}),
                 ("budget-exhausted", "safe_cycle", {"max_steps": 1}), ("move-error", "move_error", {}),
                 ("drop-order", "drop_order", {}), ("user-template", "user_template", {})]
        for name, source, options in cases:
            before = json.loads((ROOT / "evidence" / f"{name}.json").read_text())
            after = check(source_example(source), **options)
            with self.subTest(case=name):
                for key in ("status", "exit_code", "source", "lifetime_mode", "summary", "concrete", "internal_unmatched_errors"):
                    self.assertEqual(after[key], before[key])
                stripped = copy.deepcopy(after["static"])
                self.assertEqual(stripped.pop("explanation_failures"), [])
                for diagnostic in stripped["diagnostics"]:
                    diagnostic.pop("why_live", None)
                self.assertEqual(stripped, before["static"])
        witness = json.loads((ROOT / "evidence" / "witnesses" / "W001.json").read_text())
        self.assertTrue(replay(source_example("loop_conflict"), witness)["verified"])

    def test_independent_exhaustive_simple_path_oracle(self):
        stats = audit_generated()
        self.assertEqual(stats["graphs"], 96)
        self.assertEqual(stats["queries"], 1920)
        self.assertGreater(stats["positive_queries"], 0)
        self.assertGreater(stats["negative_queries"], 0)


if __name__ == "__main__":
    unittest.main()
