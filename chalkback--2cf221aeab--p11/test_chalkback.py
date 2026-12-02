import copy
import random
import json
import unittest
from pathlib import Path
from chalkback import VM, Debugger, Fault, compile_source, replay, unique_fields, compare_writes


class Semantics(unittest.TestCase):
    def test_oracle(self):
        rng = random.Random(1274)
        for _ in range(80):
            pairs = [(rng.randint(-20, 20), rng.randrange(1, 16)) for _ in range(12)]
            source = "\n".join(f"push {x}\npush {y}\ndiv\nprint" for x, y in pairs) + "\nhalt"
            vm = VM(source)
            snapshots = []
            while not vm.halted:
                snapshots.append(vm.trace())
                vm.step()
            self.assertEqual(vm.output, [a // b for a, b in pairs])
            for target in reversed(snapshots):
                vm.back()
                self.assertEqual(vm.trace(), target)

    def test_atomic_faults(self):
        for source in ["div", "push 1\npush 0\ndiv", "load missing",
                       "push 9223372036854775807\npush 1\nadd", "push 2"]:
            vm = VM(source)
            while True:
                prior, history = vm.trace(), list(vm.history)
                try:
                    vm.step()
                except Fault:
                    self.assertEqual(vm.trace(), prior)
                    self.assertEqual(list(vm.history), history)
                    break

    def test_compile(self):
        for source in ["", "x: halt\nx:", "jmp gone", "jz x\nx:", "push overflow", "wat",
                       "push 9223372036854775808", "halt arg", "push 1\njmp -2"]:
            with self.subTest(source=source), self.assertRaises(Fault):
                compile_source(source)

    def test_break_and_budget(self):
        vm = VM("again: push 0\njz again\nhalt", 1)
        dbg = Debugger(vm)
        dbg.command(["break", "again"])
        self.assertEqual(dbg.run(10), "break")
        self.assertEqual(vm.steps, 0)
        self.assertEqual(dbg.run(10), "break")
        self.assertEqual(vm.steps, 2)
        with self.assertRaises(Fault):
            vm.back(2)
        self.assertEqual(vm.steps, 2)
        dbg.command(["clear", "again"])
        self.assertEqual(dbg.run(7), "budget")
        self.assertEqual(vm.steps, 9)
        self.assertEqual(len(vm.history), 1)

    def test_replay(self):
        vm = VM(Path("examples/triangular.cb").read_text())
        while not vm.halted:
            vm.step()
        self.assertEqual(replay(vm.trace()).output, [14])
        prior = vm.trace()
        vm.back(32)
        for _ in range(32):
            vm.step()
        self.assertEqual(vm.trace(), prior)
        for key, value in [("steps", True), ("output", [15]), ("pc", 0)]:
            broken = copy.deepcopy(prior)
            broken["state"][key] = value
            with self.assertRaises(Fault):
                replay(broken)

    def test_duplicate_certificate_field(self):
        with self.assertRaisesRegex(Fault, "duplicate trace field a"):
            json.loads('{"state":{"a":0,"a":1}}', object_pairs_hook=unique_fields)

    def test_reverse_watch(self):
        vm = VM("push 7\ndup\nstore x\nstore x\nhalt")
        while not vm.halted:
            vm.step()
        vm.reverse_watch("x")
        self.assertEqual(vm.steps, 2)
        self.assertEqual(vm.stack, [7, 7])
        self.assertNotIn("x", vm.env)
        known = vm.trace()
        with self.assertRaisesRegex(Fault, "no earlier change"):
            vm.reverse_watch("x")
        self.assertEqual(vm.trace(), known)

    def test_seek_oracle(self):
        source = Path("examples/triangular.cb").read_text()
        forward = VM(source, 0)
        snapshots = [forward.trace()]
        while not forward.halted:
            forward.step()
            snapshots.append(forward.trace())
        dbg = Debugger(VM(source, 3))
        dbg.run(200)
        dbg.command(["break", "loop"])
        dbg.command(["watch", "total"])
        for target in reversed(range(len(snapshots))):
            dbg.command(["seek", str(target)])
            self.assertEqual(dbg.vm.trace(), snapshots[target])
            self.assertEqual(len(dbg.vm.history), min(3, target))
        self.assertEqual(dbg.run(100), "watch total")
        self.assertEqual(dbg.run(100), "break")

    def test_reverse_window_cutoff(self):
        dbg = Debugger(VM("push 3\nstore x\nload x\nprint\nhalt", 2))
        dbg.run(200)
        state = dbg.vm.trace()
        history = list(dbg.vm.history)
        with self.assertRaisesRegex(Fault, "seek 3"):
            dbg.command(["reverse-watch", "x"])
        for target in ["-1", "6", "x"]:
            with self.assertRaises(ValueError):
                dbg.command(["seek", target])
        self.assertEqual(dbg.vm.trace(), state)
        self.assertEqual(list(dbg.vm.history), history)
        dbg.command(["seek", "3"])
        dbg.command(["reverse-watch", "x"])
        self.assertEqual(dbg.vm.steps, 1)
        self.assertEqual(dbg.vm.stack, [3])

    def test_compare_by_ordinal(self):
        def finish(code):
            vm = VM(code, 0)
            while not vm.halted:
                vm.step()
            return vm.trace()
        left = finish("push 2\nstore x\npush 2\nstore x\nhalt")
        right = finish("# empty first line\npush 2\nstore x\nhalt")
        for a, b, side in [(left, right, "left"), (right, left, "right")]:
            diff = compare_writes(a, b, "x")["first_difference"]
            self.assertEqual(diff["ordinal"], 2)
            self.assertEqual(diff[side], {"step": 4, "before_step": 3, "previous": 2,
                                           "value": 2, "source_line": 4})
            self.assertIsNone(diff["right" if side == "left" else "left"])
            self.assertIsNone(compare_writes(a, b, "x", True)["first_difference"])
        self.assertEqual(compare_writes(left, right, "missing")["left_count"], 0)

    def test_comparison_verifies_tail_after_mismatch(self):
        left = json.loads(Path("evidence/lesson.json").read_text())
        right = json.loads(Path("evidence/corrected.json").read_text())
        diff = compare_writes(left, right, "total")["first_difference"]
        self.assertEqual((diff["ordinal"], diff["left"]["value"], diff["right"]["value"]), (2, 5, 4))
        right["state"]["output"] = [0]
        for a, b in [(left, right), (right, left)]:
            with self.assertRaisesRegex(Fault, "replay mismatch"):
                compare_writes(a, b, "total")

    def test_context_ends_on_matching_witness(self):
        left, right = (json.loads(Path(f"evidence/{name}.json").read_text())
                       for name in ["lesson", "corrected"])
        result = compare_writes(left, right, "total", context=3)["context"]
        for side, step, value in [("left", 12, 5), ("right", 10, 4)]:
            sample = result[side]
            self.assertEqual(sample["anchor"], "write")
            self.assertEqual(sample["through_step"], step)
            self.assertEqual([frame["step"] for frame in sample["frames"]], list(range(step-2, step+1)))
            last = sample["frames"][-1]
            self.assertEqual((last["op"], last["stack_top_before"], last["watched_before"],
                              last["watched_after"]), ("store", [value], 0, value))
        self.assertNotIn("context", compare_writes(left, left, "n", context=3))

    def test_context_missing_and_empty(self):
        left = json.loads(Path("evidence/lesson.json").read_text())
        empty = VM("halt").trace()
        context = compare_writes(empty, left, "total", context=32)["context"]
        self.assertEqual(context["left"], {"anchor":"end-of-prefix", "through_step":0,"frames":[]})
        self.assertEqual(context["right"]["frames"][-1]["watched_after"], 0)
        vm = VM("push 9\nprint\nhalt")
        while not vm.halted:
            vm.step()
        context = compare_writes(left, vm.trace(), "total", context=1)["context"]["right"]
        self.assertEqual(context["anchor"], "end-of-prefix")
        self.assertEqual([f["op"] for f in context["frames"]], ["halt"])
        for n in [-1, 33]:
            with self.assertRaises(Fault):
                compare_writes(left, empty, "total", context=n)

    def test_store_watch(self):
        vm = VM("push 1\ndup\nstore x\nstore x\nhalt")
        dbg = Debugger(vm)
        dbg.command(["watch", "x"])
        self.assertEqual(dbg.run(5), "watch x")
        self.assertEqual(dbg.run(5), "halt")
        vm.back(3)
        self.assertEqual(vm.stack, [1, 1])
        self.assertEqual(vm.env, {})


if __name__ == "__main__":
    unittest.main()
