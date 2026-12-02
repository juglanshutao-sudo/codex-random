"""Use a real SVG text engine to check generated title ink bounds."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree as ET

ROOT = Path(__file__).parent
SVG = "{http://www.w3.org/2000/svg}"


class TitleTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("inkscape"), "optional Inkscape renderer")
    def test_wide_names_fit(self):
        for name in ["W" * 40, "潮门雕塑" * 10, "潮" * 100]:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                folder = Path(tmp)
                source = dict(name=name, front=["#"], right=["#"], top=["#"])
                (folder/"name.json").write_text(json.dumps(source), encoding="utf-8")
                subprocess.run([sys.executable, str(ROOT/"foundry.py"), str(folder/"name.json"), str(folder/"out")],
                               check=True, capture_output=True)
                proof = folder/"out/proof.svg"
                xml = ET.parse(proof)
                self.assertIn(name, xml.findtext(SVG+"title"))
                self.assertEqual(json.loads((folder/"out/report.json").read_text())["name"], name)
                labels = [elem for elem in xml.findall(SVG+"text") if 62 <= float(elem.get("y")) <= 123]
                for i, node in enumerate(labels):
                    node.set("id", f"checked-title-{i}")
                self.assertTrue(labels)
                self.assertEqual("".join(node.text or "" for node in labels), name)
                # Inkscape can report the actual bounds of text even beyond the page.
                ET.register_namespace("", SVG[1:-1])
                xml.write(proof, encoding="utf-8")
                result = subprocess.run(["inkscape", "--query-all", str(proof)], check=True, capture_output=True,
                                        text=True, env={**os.environ, "XDG_CACHE_HOME": tmp, "INKSCAPE_PROFILE_DIR": tmp})
                measurements = [line.split(",") for line in result.stdout.splitlines() if line.startswith("checked-title-")]
                self.assertEqual(len(measurements), len(labels))
                for _, x, y, w, h in measurements:
                    self.assertGreaterEqual(float(x), 35)
                    self.assertLessEqual(float(x)+float(w), 903)
                    self.assertGreaterEqual(float(y), 61)
                    self.assertLessEqual(float(y)+float(h), 126)
