import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from atlas import Bank, FormatError, grid, matches, read_hydra
from examples.build_bank import build

HERE = Path(__file__).resolve().parent
EXAMPLE = HERE/"examples/two-reeds.sf2"


class Mapping(unittest.TestCase):
    def test_reproducible_bank(self):
        self.assertEqual(build(),EXAMPLE.read_bytes())

    def test_global_override_and_intersection(self):
        bank=Bank(EXAMPLE)
        self.assertEqual(bank.presets,[(0,0,"Reed crossing")])
        paths=list(bank.regions(0))
        self.assertEqual([(r.sample,r.key,r.velocity,r.preset_bag,r.instrument_bag) for r in paths],
                         [("Air reed",(60,84),(10,90),1,1),("Buzz reed",(70,88),(70,120),1,2)])
        rows=grid(paths)
        for v in range(1,128):
            for k in range(128):
                expected=int(60<=k<=84 and 10<=v<=90)+int(70<=k<=88 and 70<=v<=120)
                self.assertEqual(rows[v-1][k],expected)

    def test_incomplete_and_invalid_links(self):
        raw=build()
        for bad in (b"",raw[:-3],raw.replace(b"pmod",b"----"),
                    raw.replace(b"pgen\x10\0\0\0",b"pgen\xff\xff\xff\xff")):
            with self.assertRaises(FormatError):
                read_hydra(bad)
        with TemporaryDirectory() as folder:
            f=Path(folder)/"bad.sf2"
            d=bytearray(raw)
            start=raw.index(b"pgen")+8
            d[start+10]=255
            f.write_bytes(d)
            with self.assertRaisesRegex(FormatError,"invalid terminal link"):
                Bank(f)

    def test_cli_reopen_and_failure(self):
        with TemporaryDirectory() as folder:
            pic=Path(folder)/"out.svg"
            cmd=[sys.executable,str(HERE/"atlas.py"),str(EXAMPLE),"--preset","0:0"]
            data=json.loads(subprocess.check_output(cmd+["--at","72:80","--svg",str(pic)]))
            self.assertEqual(len(data["probe"]["paths"]),2)
            self.assertIn("Reed crossing",pic.read_text())
            for extra in (["--at","32:0"],["--svg",str(EXAMPLE)]):
                out=subprocess.run(cmd+extra,capture_output=True)
                self.assertEqual(out.returncode,2)
            self.assertEqual(build(),EXAMPLE.read_bytes())


if __name__=="__main__":
    unittest.main()
