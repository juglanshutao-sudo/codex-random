"""A reviewer/status update must not change the production source binding."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT=Path(__file__).resolve().parents[1]/"scripts/source_manifest.py"


class StableManifestTests(unittest.TestCase):
    def test_bookkeeping_changes_do_not_invalidate_source(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); (root/"plate_layout").mkdir(); (root/"plate_layout/core.py").write_text("value = 1\n")
            out=root/"manifest.json"; cmd=[sys.executable,str(SCRIPT),"--root",str(root),"--out",str(out)]
            p=subprocess.run(cmd,capture_output=True,text=True); self.assertEqual(p.returncode,0,p.stderr)
            initial=out.read_bytes()
            (root/"docs/reviews").mkdir(parents=True)
            (root/"docs/reviews/independent.md").write_text("Review binds source digest; no circular membership")
            for file in ["project.json","docs/owner-report.md","docs/iterations.md","docs/visual-review.md"]:
                (root/file).write_text("new bookkeeping status")
            p=subprocess.run(cmd+["--check"],capture_output=True,text=True); self.assertEqual(p.returncode,0,p.stdout+p.stderr)
            self.assertEqual(out.read_bytes(),initial)

    def test_changed_source_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); (root/"plate_layout").mkdir(); source=root/"plate_layout/core.py"; source.write_text("value = 1\n")
            cmd=[sys.executable,str(SCRIPT),"--root",str(root),"--out",str(root/"manifest.json")]
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            source.write_text("value = 2\n")
            self.assertNotEqual(subprocess.run(cmd+["--check"],capture_output=True).returncode,0)

    def test_protocol_and_input_are_bound(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); (root/"docs").mkdir(); (root/"examples/v3").mkdir(parents=True)
            (root/"docs/v3-validation-protocol.md").write_text("frozen protocol")
            (root/"examples/v3/holes.json").write_text("{}")
            cmd=[sys.executable,str(SCRIPT),"--root",str(root),"--out",str(root/"manifest.json")]
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            paths={item["path"] for item in json.loads((root/"manifest.json").read_text())["files"]}
            self.assertIn("docs/v3-validation-protocol.md",paths); self.assertIn("examples/v3/holes.json",paths)


if __name__=="__main__": unittest.main()
