import itertools
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import rill
from followup import catalog


class FollowupTests(unittest.TestCase):
    def test_padded_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            src, binary, txt = d/'src', d/'file', d/'txt'
            cli = [sys.executable, str(Path(rill.__file__))]
            src.write_text("0"*21+"1\n"+"0"*5000+str(rill.LIMIT)+"\n")
            subprocess.run(cli+["encode",src,binary], check=True)
            subprocess.run(cli+["decode",binary,txt], check=True)
            self.assertEqual(txt.read_text(), f"1\n{rill.LIMIT}\n")
            before = binary.read_bytes()
            src.write_text(str(rill.LIMIT + 1))
            res = subprocess.run(cli+["encode",src,binary], capture_output=True)
            self.assertEqual(res.returncode, 2)
            self.assertEqual(binary.read_bytes(), before)

    def test_mixed_tags_and_budget(self):
        values = list(itertools.accumulate([0]*32 + [0]*31+[1<<60], initial=0))
        data, b = rill.encode(values, "hybrid")
        self.assertEqual(rill.decode(data), values)
        self.assertEqual(b.escaped_blocks, 1)
        self.assertEqual(data[19], 0)
        self.assertEqual(data[24], 255)
        self.assertEqual(b.tags, 2)
        self.assertLess(len(data), len(rill.encode(values,"rice")[0]))
        mutated = bytearray(data)
        mutated[4] = 1
        with self.assertRaises(ValueError):
            rill.decode(mutated)
        mutated[4] = 2
        mutated[24] = 254
        with self.assertRaises(ValueError):
            rill.decode(mutated)

    def test_catalog(self):
        stamps = catalog(Path(__file__).parent / "data" / "usgs-20240101.csv")
        self.assertEqual(len(stamps), 332)
        self.assertEqual(stamps[0], 1704067220753)
        self.assertEqual(stamps[-1], 1704153038279)
