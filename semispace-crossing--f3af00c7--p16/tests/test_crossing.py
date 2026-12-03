import json
import random
import subprocess
import sys
import unittest
from pathlib import Path

from crossing import replay
from semispace import Heap, Ref

ROOT = Path(__file__).resolve().parents[1]


class CrossingTest(unittest.TestCase):
    def example(self, which, capacity):
        source = (ROOT / "examples" / f"{which}.heap").read_text()
        return replay(source, capacity, verify=True, keep_going=True)

    def test_diamond_forwarding_and_writes(self):
        log = self.example("crossing", 20)
        self.assertFalse(any("error" in s for s in log["steps"]))
        scans = [s["collections"][0] for s in log["steps"] if s["collections"]]
        self.assertEqual([(g["old_base"], g["new_base"]) for g in scans], [(0, 20), (20, 0)])
        self.assertEqual([(g["used_before"], g["live"]) for g in scans], [(12, 10), (10, 10)])
        for g in scans:
            self.assertEqual(len(g["moves"]), 4)
            self.assertEqual(len({m["new"] for m in g["moves"]}), 4)
            self.assertEqual(g["events"][-1]["scan"], g["events"][-1]["free"])
            self.assertTrue(all(g["new_base"] <= e["scan"] <= e["free"] <= g["new_base"] + 20
                                for e in g["events"]))
        observed = [s["result"] for s in log["steps"] if s["instruction"].startswith("read ")]
        self.assertEqual(observed, [0, 73, 73])
        self.assertEqual([s["result"] for s in log["steps"] if s["instruction"].startswith("alias ")],
                         [True, True, True])

    def test_transit_is_the_only_reachable_source(self):
        log = self.example("transit", 6)
        gc = log["steps"][3]["collections"][0]
        self.assertEqual(gc["moves"], [dict(old=0, new=6, words=2)])
        self.assertEqual(gc["events"][1]["source"], "argument 0")
        self.assertEqual(log["steps"][3]["roots"], {"envelope": "@8"})
        self.assertEqual(log["steps"][-1]["result"], 41)

    def test_exhaustion_rolls_back_ownership_and_can_resume(self):
        rows = self.example("recovery", 6)["steps"]
        self.assertIn("available 3", rows[1]["error"])
        self.assertEqual(rows[1]["roots"], {"pin": "@6"})
        self.assertEqual(rows[2]["result"], 0)
        self.assertEqual(rows[4]["used"], 6)
        self.assertEqual(rows[5]["result"], 5)

    def test_oversized_request_and_duplicate_consumption(self):
        r = replay("alloc a 9\nalloc fail !a 1 2 3\nalloc b !a !a\nalias $b.0 $b.1", 5,
                   verify=True, keep_going=True)
        # In this branch the object fits alone, but coexistence with a does not.
        self.assertIn("error", r["steps"][1])
        self.assertEqual(r["steps"][-1]["result"], True)
        r = replay("alloc a\nalloc over !a 1 2\nread $a", 2, verify=True, keep_going=True)
        self.assertEqual(r["steps"][1]["collections"], [])
        self.assertEqual(r["steps"][2]["result"], "@0")

    def test_inactive_old_header_contains_physical_forward(self):
        from semispace import Forward
        h = Heap(3)
        h.run(["alloc", "a", "0"])
        h.run(["gc"])
        self.assertEqual(h.arena[0], Forward(Ref(3)))
        self.assertEqual(h.run(["read", "$a.0"]), 0)

    def test_validation_has_no_partial_semantic_write(self):
        r = replay("alloc a 1\nalloc b !a $missing\nwrite $a 2 1\nwrite $a 0 $a.0.0\n"
                   "alias $a 0\nbind x $a.0\ndrop x\nread $a.0", 4, True, True)
        self.assertEqual(sum("error" in row for row in r["steps"]), 6)
        self.assertEqual(r["steps"][-1]["result"], 1)

    def test_empty_space_and_deep_nonrecursive_cycle(self):
        size = 1200
        program = ["gc", "alloc end 0", "bind first $end"]
        program += ["alloc end !end"] * size
        program += ["write $first 0 $end", "drop first", "gc", "gc"]
        r = replay("\n".join(program), 2 * (size + 1), verify=False)
        self.assertEqual(len(r["graph"]["objects"]), size + 1)
        self.assertEqual(r["graph"]["objects"][-1], [{"ref": 0}])

    def test_generated_instruction_sequences(self):
        for seed in range(32):
            rng = random.Random(seed)
            roots = list("abcd")
            cmds = []
            for _ in range(120):
                a, b = rng.choices(roots, k=2)
                val = rng.choice(["$" + b, str(rng.randrange(-2, 12)), "$" + b + ".0"])
                cmds.append(rng.choice([f"alloc {a} {val}", f"alloc {a} !{b} {val}",
                                        f"write ${a} 0 {val}", f"bind {a} ${b}", f"drop {a}",
                                        f"alias ${a} ${b}", "gc", f"read ${a}.0", f"alloc {a} 0 1"]))
            replay("\n".join(cmds), 9 + seed % 7, verify=True, keep_going=True)

    def test_cli_prefix_error_and_json_output(self):
        r = subprocess.run([sys.executable, str(ROOT / "crossing.py"), "-", "--json", "--verify"],
                           input="alloc a 4\nread $absent\nread $a.0\n", text=True, capture_output=True)
        self.assertEqual(r.returncode, 2)
        self.assertEqual(len(json.loads(r.stdout)["steps"]), 2)


if __name__ == "__main__":
    unittest.main()
