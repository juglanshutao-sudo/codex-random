"""Subprocess regressions cover invalid mailbags and a continuous simulated channel."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from fountain import erasures, lost_sequences

ROOT = Path(__file__).resolve().parent


class CliTests(unittest.TestCase):
    def setUp(self):
        self.files = tempfile.TemporaryDirectory()
        self.addCleanup(self.files.cleanup)
        self.out = Path(self.files.name)

    def call(self, *args, expected=0):
        cmd = [sys.executable, "-B", str(ROOT / "post.py"), *map(str, args)]
        res = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(res.returncode, expected, res.stderr + res.stdout)
        return res

    def test_unpeelable_contradiction(self):
        bag = dict(format="soliton-post/1", k=3, length=3, width=1, sha256="0"*64,
                   packets=[[0,"03","00"],[1,"05","00"],[2,"06","01"]])
        mail, dest = self.out/"bag", self.out/"result"
        mail.write_text(json.dumps(bag))
        dest.write_bytes(b"existing letter")
        res = self.call("receive", mail, dest, expected=1)
        self.assertIn("contradictory",res.stderr)
        self.assertEqual(dest.read_bytes(), b"existing letter")
        bag["packets"][-1][2] = "00"
        mail.write_text(json.dumps(bag))
        res = self.call("receive", mail, dest, expected=2)
        self.assertEqual(json.loads(res.stdout)["status"], "rank_deficient")
        self.assertEqual(dest.read_bytes(), b"existing letter")

    def test_split_channel(self):
        def bag(start,count):
            sent, recv = self.out/f"s{start}-{count}", self.out/f"r{start}-{count}"
            self.call("send", ROOT/"examples"/"letter.bin", sent, "--seed",7,
                      "--count",count,"--start",start,"--k",24)
            self.call("erase",sent,recv,"--loss",.23,"--seed",11)
            return json.loads(recv.read_text())["packets"]
        full = bag(0,64)
        self.assertEqual(len(full),55)
        self.assertEqual(full,bag(0,32)+bag(32,32))

    def test_sparse_and_out_of_order_channel(self):
        seq = [8192, 102, 0, 4097, 4095, 17, 4096]
        channel = erasures(71,.4)
        expected = {i for i in range(max(seq)+1) if next(channel) and i in seq}
        self.assertEqual(lost_sequences(seq,71,.4),expected)
        self.assertEqual(lost_sequences([2**32-1],71,1),{2**32-1})


if __name__ == "__main__":
    unittest.main()
