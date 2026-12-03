import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

class Contract(unittest.TestCase):
    def test错容器经命令行指明字段(self):
        original=json.loads((ROOT/"score.json").read_text())
        cases=[(("frames",),[]),(("listeners",),["A","B"]),(("events",),{}),
               (("door",),[]),(("events",0),"steps"),(("listeners","A"),[])]
        with tempfile.TemporaryDirectory() as directory:
            d=Path(directory)
            for keys,invalid in cases:
                with self.subTest(field=keys):
                    s=copy.deepcopy(original)
                    parent=s
                    for key in keys[:-1]:
                        parent=parent[key]
                    parent[keys[-1]]=invalid
                    score=d/"score.json"
                    score.write_text(json.dumps(s))
                    p=subprocess.run([sys.executable,ROOT/"src/render.py","--score",score,
                                      "--out",d/"render"],text=True,capture_output=True)
                    self.assertEqual(p.returncode,2,p.stderr)
                    self.assertIn(str(keys[0]),p.stderr)
                    self.assertNotIn("Traceback",p.stderr)
                    self.assertFalse((d/"render").exists())
