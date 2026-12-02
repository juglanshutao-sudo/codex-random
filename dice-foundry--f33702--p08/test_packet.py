import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
import csv

HERE = Path(__file__).resolve().parent
def cli(*args):
    return subprocess.run([sys.executable, str(HERE / "press.py"), *map(str,args)], capture_output=True, text=True)

class Packet(unittest.TestCase):
    def test_reopen_audit_and_print(self):
        with tempfile.TemporaryDirectory() as tmp:
            p, q = Path(tmp)/"p", Path(tmp)/"q"
            for result in (cli("solve", HERE/"examples/three-cubes.json", p), cli("open",p/"design.json",q)):
                self.assertEqual(result.returncode, 0, result.stderr)
            for f in ("matrix.csv", "witness.csv", "inventory.csv", "table-kit.pdf"):
                self.assertEqual((p/f).read_bytes(), (q/f).read_bytes())
            design = json.loads((p/"design.json").read_text())
            for i, (name, faces) in enumerate(design["faces"].items(), 1):
                root = ET.parse(p/f"sheet-{i}.svg").getroot()
                self.assertEqual((root.attrib["width"],root.attrib["height"]),("210mm","297mm"))
                self.assertCountEqual([int(node.text) for node in root.iter() if node.get("class")=="face-value"],faces)
                self.assertEqual(len([e for e in root.iter() if e.get("class")=="tab-fold"]),7)
            with (p/"witness.csv").open() as f:
                witnessed = list(csv.DictReader(f))
            self.assertEqual(len(witnessed), 9*36)
            self.assertEqual(sum(row['outcome']=='win' for row in witnessed if row['left']=='Ember' and row['right']=='Tide'),20)

if __name__=="__main__":
    unittest.main()
