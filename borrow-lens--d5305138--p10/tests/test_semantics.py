import copy
import random
from pathlib import Path
import unittest

from borrow_lens.analysis import liveness
from borrow_lens.interpreter import FutureUse, replay
from borrow_lens.model import InputError, parse
from borrow_lens.report import check


ROOT = Path(__file__).resolve().parents[1]


def tiny(body, declarations="owner x\nowner y\nref r\nref s"):
    return parse(declarations + "\nentry start\nstart:\n" + body + "\nreturn\n", "case.own")


def example(name):
    path = ROOT / "examples" / f"{name}.own"
    return parse(path.read_text(), path.name)


class KnownAnswerTests(unittest.TestCase):
    def assert_first(self, program, code, **kwargs):
        report = check(program, **kwargs)
        self.assertFalse(report["internal_unmatched_errors"])
        self.assertEqual(report["status"], "witnessed_error")
        self.assertEqual(report["concrete"]["witnesses"][0]["diagnostic"]["code"], code)
        return report

    def test_last_use_is_accepted_but_lexical_baseline_rejects(self):
        p = example("last_use")
        self.assertEqual(check(p)["status"], "accepted")
        self.assert_first(p, "BL004", mode="lexical")

    def test_use_after_move(self):
        self.assert_first(example("move_error"), "BL001")

    def test_multiple_shared_borrows_and_owner_read_are_valid(self):
        p = tiny("new x\nborrow r = &x\nborrow s = &x\nuse x\nuse r\nuse s\ndrop x")
        self.assertEqual(check(p)["status"], "accepted")

    def test_mutable_borrow_conflicts_with_live_shared(self):
        self.assert_first(example("borrow_conflict"), "BL004")

    def test_owner_read_is_blocked_by_live_mutable(self):
        self.assert_first(tiny("new x\nborrow r = &mut x\nuse x\nuse r"), "BL004")

    def test_owner_write_is_blocked_by_live_shared(self):
        self.assert_first(tiny("new x\nborrow r = &x\nwrite x\nuse r"), "BL004")

    def test_cannot_write_through_shared_reference(self):
        self.assert_first(tiny("new x\nborrow r = &x\nwrite r"), "BL005")

    def test_drop_order_and_double_drop(self):
        self.assert_first(example("drop_order"), "BL004")
        self.assert_first(tiny("new x\ndrop x\ndrop x"), "BL001")

    def test_dropped_reference_cannot_be_used(self):
        self.assert_first(tiny("new x\nborrow r = &x\ndrop r\nuse r"), "BL002")

    def test_new_and_move_cannot_overwrite_live_destination(self):
        self.assert_first(tiny("new x\nnew x"), "BL003")
        self.assert_first(tiny("new x\nnew y\nmove y <- x"), "BL003")

    def test_self_move_is_a_specific_error(self):
        self.assert_first(tiny("new x\nmove x <- x"), "BL007")

    def test_uninitialized_borrow_and_reference_use(self):
        self.assert_first(tiny("borrow r = &x\nuse r"), "BL001")
        self.assert_first(tiny("use r"), "BL002")

    def test_move_destination_and_resource_recreation(self):
        p = tiny("new x\nmove y <- x\nuse y\ndrop y\nnew x\nuse x\ndrop x")
        self.assertEqual(check(p)["status"], "accepted")

    def test_reference_rebind_kills_the_old_binding(self):
        p = tiny("new x\nborrow r = &x\nuse r\nborrow r = &mut x\nwrite r\ndrop r\ndrop x")
        for mode in ("nll", "lexical"):
            self.assertEqual(check(p, mode)["status"], "accepted")

    def test_may_path_is_not_an_executable_witness(self):
        report = check(example("may_only"))
        self.assertEqual(report["status"], "static_may_only")
        self.assertTrue(report["concrete"]["complete"])
        self.assertEqual(report["concrete"]["input_assignments_checked"], 2)
        self.assertEqual(report["summary"]["saved_witnesses"], 0)
        self.assertEqual(report["static"]["diagnostics"][0]["classification"], "static_may")

    def test_loop_backedge_keeps_reference_live(self):
        report = self.assert_first(example("loop_conflict"), "BL004")
        witness = report["concrete"]["witnesses"][0]
        self.assertEqual(witness["inputs"], {"stop": False})
        node = report["static"]["nodes"][witness["diagnostic"]["node"]]
        self.assertIn("reader", node["live_in"])

    def test_repeated_state_closes_safety_but_is_not_termination(self):
        report = check(example("safe_cycle"))
        self.assertEqual(report["status"], "accepted")
        self.assertEqual(report["concrete"]["closed_cycles"], 1)
        self.assertEqual(report["concrete"]["outcomes"][0]["outcome"], "cycle")

    def test_budget_exhaustion_is_inconclusive(self):
        report = check(example("safe_cycle"), max_steps=1)
        self.assertEqual(report["status"], "inconclusive")
        self.assertEqual(report["exit_code"], 3)
        self.assertFalse(report["concrete"]["complete"])

    def test_budget_can_leave_unenumerated_inputs(self):
        report = check(example("may_only"), max_states=1)
        self.assertFalse(report["concrete"]["complete"])
        self.assertLess(report["concrete"]["input_assignments_checked"], 2)

    def test_fixed_input_does_not_claim_global_concrete_coverage(self):
        report = check(example("loop_conflict"), fixed_inputs={"stop": True})
        self.assertEqual(report["status"], "static_may_only")
        self.assertEqual(report["concrete"]["scope"], "specified_input_slice")
        self.assertEqual(report["concrete"]["input_assignments_total"], 1)

    def test_mutable_booleans_execute_deterministic_loop(self):
        p = parse("bool again = true\nentry head\nhead:\nbranch again ? body : done\n"
                  "body:\nset again = !again\njump head\ndone:\nreturn\n")
        report = check(p)
        self.assertEqual(report["status"], "accepted")
        self.assertEqual(report["concrete"]["outcomes"][0]["outcome"], "return")
        self.assertEqual(report["concrete"]["states_executed"], 5)

    def test_saved_witness_replays_and_rejects_tampering(self):
        p = example("loop_conflict")
        witness = check(p)["concrete"]["witnesses"][0]
        self.assertTrue(replay(p, witness)["verified"])
        for field, value in (("source_sha256", "bad"), ("node_path", [999]), ("inputs", {"stop": True}),
                             ("lifetime_mode", [])):
            changed = copy.deepcopy(witness)
            changed[field] = value
            with self.subTest(field=field), self.assertRaises(InputError):
                replay(p, changed)

    def test_replay_recomputes_states_instead_of_trusting_cached_trace(self):
        p = example("move_error")
        witness = check(p)["concrete"]["witnesses"][0]
        witness["trace"] = [{"before": "made up"}]
        actual = replay(p, witness)
        self.assertIsInstance(actual["trace"][0]["before"], dict)


class ParserTests(unittest.TestCase):
    def test_error_has_source_line_and_column(self):
        with self.assertRaises(InputError) as found:
            parse("owner x\nentry start\nstart:\n  move y <- x\nreturn", "own.own")
        self.assertEqual((found.exception.span.line, found.exception.span.column), (4, 3))
        self.assertIn("undeclared name 'y'", str(found.exception))

    def test_bad_programs_are_rejected(self):
        cases = ["", "entry s\ns:\n", "entry s\ns:\njump missing", "entry s\ns:\nreturn\nreturn",
                 "owner x\nowner x\nentry s\ns:\nreturn", "owner x\nentry s\ns:\nborrow x = &x\nreturn",
                 "input flag\nentry s\ns:\nset flag = true\nreturn", "entry s\ns:\nreturn;",
                 "entry missing\ns:\nreturn", "owner true\nentry s\ns:\nreturn"]
        for source in cases:
            with self.subTest(source=source), self.assertRaises(InputError):
                parse(source)

    def test_unknown_input_binding_is_actionable(self):
        with self.assertRaisesRegex(InputError, "unknown input"):
            check(example("last_use"), fixed_inputs={"missing": False})


class DifferentialTests(unittest.TestCase):
    def test_generated_programs_cover_branch_joins_and_cycles(self):
        # Frozen seed and grammar. Independent graph-search liveness and concrete
        # execution are compared with the set-valued fixed-point analyzer.
        rng = random.Random(2026120210)
        statements = ["new x", "new y", "move y <- x", "move x <- y", "use x", "use y",
                      "borrow r = &x", "borrow r = &mut x", "borrow s = &y", "borrow s = &mut x",
                      "use r", "use s", "write x", "write r", "drop x", "drop r", "drop s"]
        for case in range(180):
            def block(count):
                return "\n".join(rng.choice(statements) for _ in range(count))
            source = ("owner x\nowner y\nref r\nref s\ninput gate\nbool again = true\nentry start\n"
                      "start:\nnew x\n" + block(2) + "\nbranch gate ? left : right\nleft:\n" + block(2) +
                      "\njump join\nright:\n" + block(2) + "\njump join\njoin:\n" + block(3) +
                      "\nbranch again ? loop : done\nloop:\nset again = false\n" + block(1) +
                      "\njump join\ndone:\nreturn\n")
            p = parse(source, f"generated-{case}.own")
            before, _, _ = liveness(p)
            independent = FutureUse(p)
            for node in p.instructions:
                for reference in p.references:
                    self.assertEqual(reference in before[node.id], independent.live(node.id, reference),
                                     (case, node.id, reference))
            for mode in ("nll", "lexical"):
                result = check(p, mode, max_steps=100)
                self.assertEqual(result["internal_unmatched_errors"], [], (case, mode, source))
                self.assertTrue(result["concrete"]["complete"], (case, mode))
                for witness in result["concrete"]["witnesses"]:
                    self.assertTrue(replay(p, witness)["verified"])


if __name__ == "__main__":
    unittest.main()
