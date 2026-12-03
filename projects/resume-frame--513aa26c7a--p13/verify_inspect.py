"""Verify the archive inspector through the shell entry point and hand-worked data."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from reference import outcome


HERE = Path(__file__).resolve().parent


def cli(*args):
    return subprocess.run([sys.executable, "-B", HERE / "resume_frame.py", *args], text=True, capture_output=True)


class Inspection(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.archive = Path(self.tmp.name) / "session.json"

    def execute(self, example, *args, expected_code=0):
        result = cli("run", HERE / "examples" / (example + ".json"), "--export", self.archive, *args)
        self.assertEqual(result.returncode, expected_code, result.stderr)

    def inspect(self, *args):
        inspected = cli("inspect", self.archive, "--json", *args)
        self.assertEqual(inspected.returncode, 0, inspected.stderr)
        return json.loads(inspected.stdout)

    def test_policy_variants_and_original_semantics(self):
        source = {}
        for policy, answer in [("recover",16), ("abort",422)]:
            name = "import-" + policy
            self.execute(name)
            program = json.loads((HERE / "examples" / (name + ".json")).read_text())
            source[policy] = program["handle"]["body"]
            self.assertEqual(outcome(program), {"value":answer})
            data = self.inspect()
            self.assertEqual(data["outcome"], {"value":answer})
            one, two = data["handles"]
            self.assertEqual(two["capture"]["forwarded_through"], [one["capture"]["handler"]])
            self.assertEqual(two["capture"]["handler"]["path"], "")
            if policy == "recover":
                self.assertEqual([one["state"],two["state"]], ["returned","returned"])
                for row in [one, two]:
                    self.assertEqual(row["resume"]["frames"], row["capture"]["frames"])
                    self.assertEqual(row["return"]["value"], answer)
            else:
                self.assertEqual([one["state"],two["state"]], ["exited-without-return","never-resumed"])
                self.assertNotIn("return", one)
                self.assertNotIn("resume", two)
        self.assertEqual(source["recover"], source["abort"])

    def test_boundaries_and_filter(self):
        self.execute("import-abort")
        self.assertEqual(self.inspect("--at","0"), {"through":0, "handles":[], "unhandled":[]})
        self.assertEqual(self.inspect("--at","1")["handles"][0]["state"], "captured")
        at_two = self.inspect("--handle","1","--at","2")
        self.assertEqual(at_two["handles"][0]["state"], "resumed")
        self.assertNotIn("outcome", at_two)
        self.assertEqual(len(at_two["handles"]), 1)
        for args in [("--at","-1"), ("--at","4"), ("--at","2","--handle","2"), ("--handle","99")]:
            self.assertEqual(cli("inspect", self.archive, *args).returncode, 2)
        self.assertEqual(self.inspect("--at","3")["handles"][1]["state"], "captured")

    def test_interruption_and_unhandled_effect(self):
        self.execute("import-recover", "--limit", "14", expected_code=1)
        stopped = self.inspect()
        self.assertEqual(stopped["outcome"]["error"]["kind"], "step-limit")
        self.assertEqual(stopped["handles"][0]["state"], "resumed")
        program = Path(self.tmp.name) / "unhandled.json"
        program.write_text('{"perform":["stop",{"int":7}]}')
        self.assertEqual(cli("run", program, "--export", self.archive).returncode, 1)
        failed = self.inspect()
        self.assertEqual(failed["unhandled"], [{"event":1,"op":"stop","arg":7,"path":""}])
        self.assertEqual(failed["handles"], [])

    def test_legacy_archive_and_tampering(self):
        old = HERE / "evidence/v1/forward.run.json"
        self.assertEqual(cli("inspect", old, "--handle", "2").returncode, 0)
        data = json.loads(old.read_text())
        data["result"]["trace"][0]["captured"].reverse()
        self.archive.write_text(json.dumps(data))
        check = cli("inspect", self.archive)
        self.assertEqual(check.returncode, 2)
        self.assertIn("replay differs", check.stderr)
        self.assertEqual(check.stdout, "")


if __name__ == "__main__":
    unittest.main(verbosity=2)
