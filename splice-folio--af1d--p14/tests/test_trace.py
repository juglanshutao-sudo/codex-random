import json
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ReverseTrace(unittest.TestCase):
    def test_retyping_deletion_duplication_and_legacy_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bulletin.folio"
            shutil.copyfile(ROOT / "evidence/v1/bulletin.folio", path)
            def cmd(*args):
                return subprocess.check_output([sys.executable, str(ROOT/"splice.py"), str(path), *map(str,args)])
            def trace(*args):
                return [json.loads(line) for line in cmd("trace","r2",9,*args).splitlines()]
            snapshot = path.read_bytes()
            self.assertEqual([r["offsets"] for r in trace("--all")], [[],[9],[],[9]])
            self.assertEqual(path.read_bytes(), snapshot)
            cmd("branch","double")
            cmd("graft","double",0,0,"r2",9,14)
            cmd("splice","main",9,10,"--text","2")
            rows = trace()
            self.assertEqual([(r["target"],r["offsets"]) for r in rows],
                             [("double",[0,14]),("main",[]),("weekend",[9])])
            self.assertEqual(trace("--at","r2","r1")[1]["offsets"], [])
            self.assertTrue(all(r["origin"]=="r2" and r["source_offset"]==0 for r in rows))
            with sqlite3.connect(path) as db:
                self.assertTrue(db.execute("SELECT 1 FROM sqlite_schema WHERE name='piece_origin'").fetchone())
