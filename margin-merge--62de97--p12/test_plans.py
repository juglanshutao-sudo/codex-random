import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class SavedDecisionTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.paths = [root / name for name in ("base", "left", "right")]
        for path, text in zip(self.paths, ("start\nanchor\nold", "start\nanchor\nL", "start\nanchor\nR")):
            path.write_bytes(text.encode())
        self.plan = root / "plan.json"
        self.out = root / "approved.txt"
        self.out.write_bytes(b"previous approval")
        template = self.cli("--plan-template","-o",self.plan)
        self.assertEqual(template.returncode, 0, template.stderr)
        self.data = json.loads(self.plan.read_text())

    def cli(self, *args):
        return subprocess.run([sys.executable, Path(__file__).with_name("merge.py"),
                               *self.paths, *args], capture_output=True)

    def choose(self, item):
        self.data["decisions"]["C1"] = item
        self.plan.write_text(json.dumps(self.data))

    def test_stale_insertion(self):
        self.choose("left")
        for path, prefix in zip(self.paths, (b"basis\n", b"earlier L\n", b"earlier R\n")):
            path.write_bytes(prefix + path.read_bytes())
        new = json.loads(self.cli("--json").stdout)
        self.assertEqual(new["conflicts"], 2)
        self.assertNotEqual(new["blocks"][0]["left"]["text"], "L")
        failed = self.cli("--plan",self.plan,"-o",self.out)
        self.assertEqual(failed.returncode, 2)
        self.assertIn(b"stale",failed.stderr)
        self.assertEqual(self.out.read_bytes(), b"previous approval")

    def test_custom_bytes_and_deletion(self):
        for text in ("新稿", "fold\r\npress", "", "<<<<<<< LEFT C1\n"):
            self.choose({"text":text})
            done = self.cli("--plan",self.plan,"-o",self.out)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual(self.out.read_bytes(), b"start\nanchor\n"+text.encode())

    def test_reject_unreviewed_fields(self):
        for invalid in ({"text":123}, {"text":"L","ignored":"right"}, {"text":"X\0"}):
            self.choose(invalid)
            self.assertEqual(self.cli("--plan",self.plan,"-o",self.out).returncode,2)
        self.choose("base")
        self.assertEqual(self.cli("--plan",self.plan,"-o",self.plan).returncode,2)
        self.assertEqual(self.cli("--plan",self.plan,"-o",self.paths[0]).returncode,2)
        self.assertEqual(self.out.read_bytes(), b"previous approval")

    def test_open_draft(self):
        self.assertEqual(self.cli("--plan",self.plan).returncode,1)
        self.choose("left")
        self.assertEqual(self.cli("--plan",self.plan).stdout,b"start\nanchor\nL")


if __name__ == "__main__":
    unittest.main()
