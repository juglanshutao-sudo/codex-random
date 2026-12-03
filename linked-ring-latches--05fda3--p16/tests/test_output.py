from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))

class SafeOutput(unittest.TestCase):
    def test拒绝输入与输出同一文件(self):
        for alias in ("same","symlink","hardlink"):
            with tempfile.TemporaryDirectory() as tmp, self.subTest(alias=alias):
                directory=Path(tmp); original=directory/"board.json"
                shutil.copyfile(ROOT/"examples/three.json",original)
                before=original.read_bytes()
                output=original if alias=="same" else directory/"out.json"
                if alias=="symlink": output.symlink_to(original)
                if alias=="hardlink": os.link(original,output)
                p=subprocess.run([sys.executable,"-B",ROOT/"src/solve.py",original,"--out",output],
                                 capture_output=True,text=True)
                self.assertEqual(p.returncode,2)
                self.assertEqual(original.read_bytes(),before)
                self.assertIn("同一文件",p.stderr)

    def test写入失败保留上个证书(self):
        from solve import write_certificate
        with tempfile.TemporaryDirectory() as tmp:
            directory=Path(tmp); old=directory/"old.json"; old.write_text("old proof")
            with mock.patch("solve.os.fsync",side_effect=OSError("故障注入：写盘失败")):
                with self.assertRaises(OSError):
                    write_certificate(old,"new proof")
            self.assertEqual(old.read_text(),"old proof")
            self.assertEqual(list(directory.iterdir()),[old])
            write_certificate(old,"new proof")
            self.assertEqual(old.read_text(),"new proof")
