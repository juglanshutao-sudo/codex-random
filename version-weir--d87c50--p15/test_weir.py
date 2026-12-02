import copy
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest

from scenario import CaseError, load, validate
from weir import analyze

ROOT = Path(__file__).resolve().parent


def example(name):
    with (ROOT / "examples" / f"{name}.json").open("rb") as stream:
        return load(stream)


class ReplayTests(unittest.TestCase):
    def test_on_call_skew_and_fresh_serial_guards(self):
        r = analyze(example("on-call"))
        self.assertEqual(r["final"], {"ada": 0, "ben": 0})
        self.assertFalse(r["invariant"]["holds"])
        self.assertEqual(r["matching_serial_orders"], [])
        self.assertEqual({tuple(s["final"].values()) for s in r["serial"]}, {(0, 1), (1, 0)})
        for s in r["serial"]:
            last = s["order"][-1]
            self.assertEqual(s["observations"][last][0][-1], 0)
            self.assertIsNone(s["observations"][last][1][-1])

    def test_atomic_conflict_after_later_starter_wins(self):
        r = analyze(example("contested"))
        self.assertEqual(r["status"], {"early": "aborted", "late": "committed"})
        self.assertEqual(r["trace"][-1]["conflicts"]["stock"]["writer"], "late")
        self.assertEqual(r["final"], {"stock": 1, "receipt": 0})
        self.assertEqual(len(r["versions"]["receipt"]), 1)
        self.assertEqual(r["matching_serial_orders"], [["late"]])

    def test_reads_see_snapshot_own_pending_and_rollback(self):
        r = analyze(example("visibility"))
        self.assertEqual(r["observations"]["reader"][:2], [["read", "x", 2]] * 2)
        self.assertEqual(r["trace"][4]["source"], "own_buffer")
        self.assertEqual(r["trace"][6]["version"], 0)
        self.assertEqual(r["status"]["cancel"], "aborted")
        self.assertEqual(r["final"], {"copy": 2, "x": 4})
        self.assertEqual(r["matching_serial_orders"], [["reader", "writer"]])

    def test_read_after_commit(self):
        c = example("on-call")
        c["schedule"] = [[n, a] for n in ["Ada", "Ben"] for a in ["begin", "next", "next", "commit"]]
        r = analyze(validate(c))
        self.assertEqual(r["trace"][5]["writer"], "Ada")
        self.assertEqual(r["matching_serial_orders"], [["Ada", "Ben"]])

    def test_identical_value_still_conflicts(self):
        c = example("contested")
        c["transactions"]["late"][0]["value"] = 3
        self.assertEqual(analyze(c)["status"]["early"], "aborted")

    def test_empty_committed_projection(self):
        c = example("on-call")
        c["schedule"] = [[n, a] for n in c["transactions"] for a in ["begin", "abort"]]
        r = analyze(validate(c))
        self.assertEqual(r["matching_serial_orders"], [[]])
        self.assertEqual(r["final"], c["initial"])

    def test_final_equality_does_not_mask_incompatible_reads(self):
        c = example("on-call")
        for n, key in [("Ada", "ada"), ("Ben", "ben")]:
            c["transactions"][n][1] = {"write": key, "value": 0}
        r = analyze(validate(c))
        self.assertTrue(all(s["matches_final"] for s in r["serial"]))
        self.assertEqual(r["matching_serial_orders"], [])


class ValidationTests(unittest.TestCase):
    def test_invalid_schedules(self):
        c = example("on-call")
        additions = [
            [["Ada", "next"]], [["Ada", "begin"], ["Ada", "begin"]],
            [["Ada", "begin"], ["Ada", "commit"]], c["schedule"] + [["Ben", "abort"]],
            c["schedule"][:-1], [["C", "begin"]], [["Ada", "retry"]],
            [["Ada", "begin"]] + [["Ada", "next"]] * 3
        ]
        for schedule in additions:
            with self.subTest(schedule=schedule), self.assertRaises(CaseError):
                validate({**c, "schedule": schedule})

    def test_rejects_invalid_instructions_and_unbound_references(self):
        ops = [{"read": "bad", "as": "z"}, {"write": "ben", "from": "z"},
               {"write": "ben", "value": True}, {"write": "ben", "value": -2**63 - 1},
               {"read": "ada", "as": ["x"]}, {"write": "ada", "value": 0, "from": "x"},
               {"write": "ben", "value": 0, "when": [[], "==", 1]}]
        for op in ops:
            with self.subTest(op=op), self.assertRaises(CaseError):
                c = copy.deepcopy(example("on-call"))
                c["transactions"]["Ada"][0] = op
                validate(c)

    def test_duplicate_keys_and_size(self):
        for raw in (b'{"a":1,"a":2}', b' ' * 65537):
            with self.assertRaises(CaseError):
                load(io.BytesIO(raw))

    def test_stdin_error_has_diagnostic_and_exit_two(self):
        pr = subprocess.run([sys.executable, str(ROOT / "replay.py"), "-"],
                            input=b'{"schedule":', capture_output=True)
        self.assertEqual(pr.returncode, 2)
        self.assertIn(b"scenario error", pr.stderr)
        self.assertNotIn(b"Traceback", pr.stderr)
        self.assertEqual(pr.stdout, b"")


if __name__ == "__main__":
    unittest.main()
