import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "examples/tideglass.json"


def run_cli(*args):
    return subprocess.run([sys.executable, str(ROOT/"bead_rung.py"), *map(str, args)],
                          capture_output=True, text=True)


class CliTests(unittest.TestCase):
    def test_demo_compile_unwind_and_render(self):
        with tempfile.TemporaryDirectory() as scratch:
            out = Path(scratch)/"string"
            rendered = Path(scratch)/"again"
            compiled = run_cli("compile", SOURCE, out)
            self.assertEqual(compiled.returncode, 0, compiled.stderr)
            self.assertIn("288 beads", compiled.stdout)
            recovered = run_cli("unwind", out/"order.json")
            self.assertEqual(recovered.returncode, 0, recovered.stderr)
            self.assertEqual(json.loads(recovered.stdout), json.loads(SOURCE.read_text()))
            xml = ElementTree.parse(out/"preview.svg")
            circles = xml.findall(".//{http://www.w3.org/2000/svg}circle")
            self.assertEqual(len(circles), 24)
            again = run_cli("render", out/"order.json", rendered)
            self.assertEqual(again.returncode, 0, again.stderr)
            for name in ("sheet.pdf", "preview.svg", "faces.svg", "order.json"):
                self.assertEqual((out/name).read_bytes(), (rendered/name).read_bytes())
            refused = run_cli("compile", SOURCE, out)
            self.assertEqual(refused.returncode, 2)
            self.assertIn("already exists", refused.stderr)

    def test_invalid_order_does_not_publish_partial_bundle(self):
        with tempfile.TemporaryDirectory() as scratch:
            src = Path(scratch)/"bad.json"
            out = Path(scratch)/"bundle"
            order = json.loads((ROOT/"examples/tideglass/order.json").read_text())
            order["load_runs"].pop()
            src.write_text(json.dumps(order))
            bad = run_cli("render", src, out)
            self.assertEqual(bad.returncode, 2)
            self.assertIn("expected 288", bad.stderr)
            self.assertFalse(out.exists())
