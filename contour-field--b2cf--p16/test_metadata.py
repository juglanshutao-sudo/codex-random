"""Exercise the public reader with portable assets and conflicting semantics."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class PortableAsset(unittest.TestCase):
    def test_moved_v1_and_individual_semantic_mutations(self):
        root=Path(__file__).resolve().parent
        with tempfile.TemporaryDirectory() as folder:
            moved=Path(folder)/'relocated'
            moved.mkdir()
            original=json.loads((root/'demo/keel/field.json').read_text())
            shutil.copyfile(root/'demo/keel/field.png',moved/'field.png')
            meta=moved/'field.json'
            other=moved.parent/'proof.png'
            cmd=[sys.executable,'-B',str(root/'contour.py'),'render',str(meta),str(other),'--size','48']
            meta.write_text(json.dumps(original))
            subprocess.run(cmd,check=True,capture_output=True)
            self.assertEqual(other.read_bytes(),(root/'demo/keel/rebuilt-48.png').read_bytes())
            other.unlink()
            for key,value in [('row_order','bottom-up'),('signed_inside','negative'),('linear_data',False)]:
                with self.subTest(field=key):
                    meta.write_text(json.dumps({**original,key:value}))
                    failed=subprocess.run(cmd,capture_output=True,text=True)
                    self.assertEqual(failed.returncode,2)
                    self.assertIn(key,failed.stderr)
                    self.assertFalse(other.exists())
