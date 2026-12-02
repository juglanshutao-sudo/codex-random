import subprocess
import sys
import sqlite3
import tempfile
from pathlib import Path
import unittest

CLI = Path(__file__).resolve().parents[1] / "splice.py"


class DamagedArchive(unittest.TestCase):
    def test_late_source_damage_and_piece_gap(self):
        cases = [
            ("UPDATE chunks SET data=substr(data,1,4) WHERE origin=2", "source chunk"),
            ("DELETE FROM chunks WHERE origin=2", "source chunk"),
            ("UPDATE chunks SET data=X'0058000000D80000' WHERE origin=2", "UTF-32"),
            ("DELETE FROM pieces WHERE rev=2 AND pos=1", "piece map"),
        ]
        for damage, message in cases:
            with self.subTest(damage=damage), tempfile.TemporaryDirectory() as root:
                path = Path(root) / "sample.folio"
                def cli(*args):
                    return subprocess.run([sys.executable, str(CLI), str(path), *args], capture_output=True)
                self.assertEqual(cli("init", "--text", "甲乙丙").returncode, 0)
                self.assertEqual(cli("splice", "main", "1", "1", "--text", "新诗").returncode, 0)
                self.assertEqual(cli("show").stdout, "甲新诗乙丙".encode())
                with sqlite3.connect(path) as db:
                    db.execute(damage)
                    self.assertEqual(db.execute("PRAGMA integrity_check").fetchone()[0], "ok")
                for read in [("show",),("spans",),("locate","main","2")]:
                    result = cli(*read)
                    self.assertEqual((result.returncode,result.stdout), (2,b""))
                    self.assertIn(message.encode(), result.stderr)
                    self.assertNotIn(b"Traceback", result.stderr)
                self.assertEqual(cli("show","r1").stdout, "甲乙丙".encode())
                self.assertEqual(cli("show","main","--start","5","--end","5").returncode, 0)
                self.assertEqual(cli("locate","main","4").returncode, 0)
