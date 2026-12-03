import itertools
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parent


def run(*args, stdin=None):
    return subprocess.run([sys.executable, "-B", str(ROOT / "chorus.py"), *args],
                          cwd=ROOT, input=stdin, capture_output=True, text=True)


def protocol(*lines):
    return "\n".join(lines)


class Commands(unittest.TestCase):
    def test_known_three_role_machines(self):
        call = run("project", "examples/dispatch.chor")
        self.assertEqual(call.returncode, 0, call.stderr)
        self.assertTrue(call.stdout, "expected machines")
        machines = json.loads(call.stdout)["machines"]
        first = machines["Courier"]["states"][0]
        self.assertEqual((first["kind"], first["peer"], set(first["on"])),
                         ("receive", "Desk", {"deliver", "stop"}))

    def test_hidden_selection_reports_role_and_both_source_sites(self):
        result = run("project", "examples/hidden.chor")
        self.assertEqual(result.returncode, 1)
        for token in ["Press", "4", "5", "print", "shelve"]:
            self.assertIn(token, result.stderr)

    def test_full_loop_and_delayed_delivery(self):
        for name, trace, count in [("dispatch", "retry", 16), ("ahead", "ahead", 4)]:
            with self.subTest(name=name):
                call = run("replay", "examples/" + name + ".chor", "examples/" + trace + ".trace")
                self.assertEqual(call.returncode, 0, call.stderr)
                self.assertTrue(call.stdout, "expected event journal")
                output = json.loads(call.stdout)
                self.assertEqual(output["status"], "complete")
                self.assertEqual(len(output["steps"]), count)
                self.assertEqual(output["queues"], {})

    def test_unrelated_silent_loop_terminates_unused_role(self):
        src = protocol("roles P Q R", "start live", "live: P -> Q { ping: live }")
        call = run("project", "-", stdin=src)
        self.assertEqual(call.returncode, 0, call.stderr)
        self.assertTrue(call.stdout, "expected machine for unused role")
        mach = json.loads(call.stdout)["machines"]
        self.assertEqual(mach["R"]["states"][0]["kind"], "end")
        self.assertEqual(mach["P"]["states"][0]["on"]["ping"], 0)

    def test_global_alias_loop_rejected(self):
        call = run("project", "-", stdin=protocol("roles P Q", "start x", "x: goto y", "y: goto x"))
        self.assertEqual(call.returncode, 1)
        self.assertIn("unguarded", call.stderr)

    def test_identical_input_labels_merge_their_continuations(self):
        src = protocol("roles A B C", "start s", "s: A -> B { l: u, r: v }",
                       "u: B -> C { same: x }", "v: B -> C { same: y }",
                       "x: B -> C { left: end }", "y: B -> C { right: end }")
        call = run("project", "-", stdin=src)
        self.assertEqual(call.returncode, 0, call.stderr)
        self.assertTrue(call.stdout, "expected continuation")
        states = json.loads(call.stdout)["machines"]["C"]["states"]
        self.assertEqual(set(states[states[0]["on"]["same"]]["on"]), {"left", "right"})

    def test_known_fifo_language_all_permutations(self):
        # Hand-derived linear extensions of send-red < send-blue,
        # receive-red < receive-blue and each send < its receive.
        actions = ["Writer ! Reader red", "Writer ! Reader blue",
                   "Reader ? Writer red", "Reader ? Writer blue"]
        accepted = []
        for order in itertools.permutations(range(4)):
            call = run("replay", "examples/ahead.chor", "-", stdin="\n".join(actions[i] for i in order))
            if call.returncode == 0:
                accepted.append(order)
        self.assertEqual(accepted, [(0, 1, 2, 3), (0, 2, 1, 3)])

    def test_prefix_keeps_inflight_message(self):
        trace = "Writer ! Reader red"
        call = run("replay", "examples/ahead.chor", "-", "--prefix", stdin=trace)
        self.assertEqual(call.returncode, 0, call.stderr)
        self.assertTrue(call.stdout, "expected endpoint cursor and queues")
        self.assertEqual(json.loads(call.stdout)["queues"], {"Writer->Reader": ["red"]})
        incomplete = run("replay", "examples/ahead.chor", "-", stdin=trace)
        self.assertEqual(incomplete.returncode, 1)
        self.assertIn("incomplete", incomplete.stderr)


if __name__ == "__main__":
    unittest.main()
