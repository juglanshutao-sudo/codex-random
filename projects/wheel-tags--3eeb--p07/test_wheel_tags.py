import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent
ENTRY = ROOT / "wheel_tags.py"

class Command(unittest.TestCase):
    def call(self, *args):
        return subprocess.run([sys.executable, ENTRY, *args], capture_output=True, text=True)

    def test_sample_multitarget_two_versions_and_gap(self):
        cmd = self.call("check", "--inventory", ROOT/"examples/wheels.txt", "--target", ROOT/"examples/linux-x64.json",
                        "--target", ROOT/"examples/windows-x64.json", "--target", ROOT/"examples/linux-arm64.json",
                        "--require", "MarkupSafe>=3", "--require", "MarkupSafe==3.0.2",
                        "--require", "Packaging==24.*", "--format", "json")
        self.assertEqual(cmd.returncode, 1, cmd.stderr)
        rows = json.loads(cmd.stdout)["cells"]
        self.assertEqual(len(rows), 9)
        self.assertEqual([r["selected"]["version"] if r["selected"] else None for r in rows],
                         ["3.0.2","3.0.2","24.2","3.0.1",None,"24.2",None,None,"24.2"])

    def make_inputs(self, directory, names, tags):
        listing = directory / "input.txt"
        listing.write_text("\n".join(names), encoding="utf-8")
        target = directory / "target.json"
        target.write_text(json.dumps({"name": "test", "tags": tags}))
        return listing, target

    def test_preference_order_version_tag_build_filename(self):
        with tempfile.TemporaryDirectory() as d:
            files = ["my_tool-1.9-cp312-cp312-win_amd64.whl","My_Tool-1.10-12-py2.py3-none-any.whl",
                     "my_tool-1.10-2-py3-none-any.whl","my_tool-1.10-21-py3-none-any.whl",
                     "my_tool-1.10-cp312-cp312-win_amd64.whl","my_tool-1.11rc1-py3-none-any.whl"]
            inventory, target = self.make_inputs(Path(d), files, ["cp312-cp312-win_amd64","py3-none-any"])
            argv = ("check", "--inventory", inventory, "--target", target, "--format", "json")
            def chosen(*args):
                p = self.call(*argv, *args)
                self.assertEqual(p.returncode, 0, p.stderr)
                return json.loads(p.stdout)["cells"][0]["selected"]
            self.assertEqual(chosen("--require","My.tool")["filename"], files[4])
            target.write_text(json.dumps({"name":"test", "tags":["py3-none-any"]}))
            self.assertEqual(chosen("--require","my-tool")["filename"], files[3])
            self.assertEqual(chosen("--require","my-tool", "--pre")["version"], "1.11rc1")
            self.assertEqual(chosen("--require","my-tool==1.11rc1")["version"], "1.11rc1")

    def test_missing_reason_and_exit(self):
        with tempfile.TemporaryDirectory() as d:
            inventory, target = self.make_inputs(Path(d), ["x-2.0a1-py3-none-any.whl"], ["py3-none-any"])
            p = self.call("check", "--inventory", inventory, "--target", target, "--require","y",
                          "--require","x", "--require","x<1", "--format","json")
            self.assertEqual(p.returncode, 1)
            rows = json.loads(p.stdout)["cells"]
            self.assertEqual([r["reason"] for r in rows], ["project-absent", "no-eligible-version","no-eligible-version"])
            self.assertEqual(rows[1]["candidates"][0]["status"], "prerelease-excluded")
            self.assertEqual(rows[2]["candidates"][0]["status"], "version-excluded")

    def test_validation_and_recovery(self):
        with tempfile.TemporaryDirectory() as d:
            directory = Path(d)
            for filename, tags, req in [
                ("bad.whl",["py3-none-any"],"x"), ("dir/x-1-py3-none-any.whl",["py3-none-any"],"x"),
                ("x-1-py3-none-any.whl",["py2.py3-none-any"],"x"),
                ("x-1-py3-none-any.whl",["py3-none-any","PY3-NONE-ANY"],"x"),
                ("x-1-py3-none-any.whl",[], "x"),("x-1-py3-none-any.whl",["py3-none-any"],"x[cli]"),
            ]:
                with self.subTest(filename=filename,tags=tags,req=req):
                    inventory, target = self.make_inputs(directory, [filename], tags)
                    p = self.call("check","--inventory",inventory,"--target",target,"--require",req)
                    self.assertEqual(p.returncode, 2)
                    self.assertFalse(p.stdout)
                    self.assertNotIn("Traceback",p.stderr)
            p = self.call("capture","现场")
            self.assertEqual(p.returncode,0,p.stderr)
            target.write_text(p.stdout)
            (directory/"x-1-py3-none-any.whl").touch()
            p = self.call("check","--wheelhouse",directory,"--target",target,"--require","x","--explain")
            self.assertEqual(p.returncode,0,p.stderr)
            self.assertIn("1/1",p.stdout)
            self.assertIn("py3-none-any",p.stdout)


if __name__ == "__main__":
    unittest.main()
