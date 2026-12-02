import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from unittest.mock import patch as mock_patch
from pathlib import Path

from linker import LinkError, link, parse_object, publish, read_object

ROOT = Path(__file__).resolve().parent
EXAMPLES = [ROOT / "examples" / f"{s}.json" for s in ("driver", "fallback", "override")]
GOLD = bytes.fromhex("""
  00 00 00  a1 19 01 b2 18 c3 1d 01  00 00 00 00
  08 00 91 f0 7f  00 00 00  ee 1b 01 ed  54 00 00 00  d1 22 01
""")


def unit(name="obj", data="aa bb cc dd", syms=(), rels=(), align=1):
    return {"object": name, "sections": [{"name": ".t", "hex": data, "align": align}],
            "symbols": list(syms), "relocations": list(rels)}


def sym(name="s", binding="strong", offset=0):
    return {"section": ".t", "offset": offset, "name": name, "binding": binding}


def patch(kind="ABS8", name="s", offset=0, addend=0):
    return {"section": ".t", "type": kind, "symbol": name, "offset": offset, "addend": addend}


def run(*objects, base=0):
    return link([parse_object(obj) for obj in objects], base)


class Tests(unittest.TestCase):
    def test_hand_link(self):
        image, table = link([read_object(path) for path in EXAMPLES], 0x101)
        self.assertEqual(image, GOLD)
        self.assertEqual([r["address"] for r in table["sections"]], [0x104,0x110,0x118,0x11c,0x120])
        self.assertEqual([r["padding_before"] for r in table["sections"]], [3,4,3,0,2])
        self.assertEqual([r["value"] for r in table["patches"]], [0x119,24,0x11d,8,-16,0x122,0x11b])

    def test_all_width_limits(self):
        for bits in (8,16,32):
            for mode in ("ABS","PC"):
                lo = -(2**(bits-1)) if mode == "PC" else 0
                hi = 2**(bits-1)-1 if mode == "PC" else 2**bits-1
                for value in (lo-1,lo,hi,hi+1):
                    obj = unit(syms=[sym()], rels=[patch(mode+str(bits),addend=value)])
                    with self.subTest(mode=mode,bits=bits,value=value):
                        if lo <= value <= hi:
                            image, _ = run(obj)
                            self.assertEqual(int.from_bytes(image[:bits//8],"little",signed=mode=="PC"),value)
                        else:
                            with self.assertRaisesRegex(LinkError,"overflow"):
                                run(obj)

    def test_resolution(self):
        weak = lambda n: unit(n, syms=[sym(binding="weak",offset=1)],rels=[patch()])
        strong = unit("strong",syms=[sym(offset=2)])
        self.assertEqual(run(weak("w1"),weak("w2"))[0][4],1)
        self.assertEqual(run(weak("w1"),strong,weak("w2"))[0][0::8],bytes([6,6]))
        self.assertEqual(run(strong,weak("w1"))[0][4],2)
        with self.assertRaisesRegex(LinkError,"multiple strong"):
            run(strong,unit("other",syms=[sym()]))
        local=unit("local",syms=[sym(binding="local",offset=3)],rels=[patch()])
        self.assertEqual(run(strong,local)[0][4],7)
        with self.assertRaisesRegex(LinkError,"undefined"):
            run(local,unit("outside",rels=[patch()]))

    def test_placement_and_names(self):
        end=unit(data="aa",syms=[sym(offset=1)],rels=[patch()])
        self.assertEqual(run(end)[0],b"\x01")
        self.assertEqual(run(unit(data="aa"),base=2**32-1)[0],b"\xaa")
        for bad in (unit(data="aa bb"), end):
            with self.assertRaises(LinkError): run(bad,base=2**32-1)
        with self.assertRaisesRegex(LinkError,"image limit"):
            run(unit(align=1<<28),base=1)
        with self.assertRaisesRegex(LinkError,"duplicate object"): run(unit(),unit())
        with self.assertRaisesRegex(LinkError,"no input"): run()
        self.assertEqual(run(unit(data=""))[0],b"")

    def test_invalid_placements(self):
        inputs = [
            unit(syms=[sym(),sym(binding="weak")]), unit(align=3), unit(data="0z"),
            unit(syms=[sym(offset=5)]), unit(syms=[sym(binding="extern")]),
            unit(rels=[patch("PC64")]), unit(syms=[sym()],rels=[patch("PC32",offset=1)]),
            unit(syms=[sym()],rels=[patch("ABS16"),patch("ABS8",offset=1)]),
            unit(data="00",syms=[sym(offset=True)]), unit(rels=[{**patch(),"section":".missing"}]),
        ]
        dup=unit();dup["sections"]*=2
        for obj in [*inputs,dup,{**unit(),"relocation":[]},[]]:
            with self.subTest(obj=obj),self.assertRaises(LinkError):
                run(obj)

    def test_cli_path_cycles(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            cycle = root / "cycle"
            cycle.symlink_to("cycle")
            for args in ([*EXAMPLES, "-o", cycle], [cycle, "-o", root / "new.zip"]):
                res = subprocess.run([sys.executable, "-B", ROOT / "linker.py", *args],
                                     capture_output=True, text=True)
                self.assertEqual(res.returncode, 2, res.stderr)
                self.assertIn(str(cycle), res.stderr)
                self.assertNotIn("Traceback", res.stderr)
                self.assertTrue(cycle.is_symlink())
                self.assertFalse((root / "new.zip").exists())

    def test_publish_error_preserves_pair(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "result.zip"
            image, table = run(unit())
            publish(target, image, table)
            old = target.read_bytes()
            with mock_patch("linker.os.replace", side_effect=OSError("publication failed")):
                with self.assertRaisesRegex(OSError, "publication failed"):
                    publish(target, b"replacement", {})
            self.assertEqual(target.read_bytes(), old)
            self.assertEqual(list(Path(folder).iterdir()), [target])

    def test_cli_transaction(self):
        with tempfile.TemporaryDirectory() as folder:
            archive=Path(folder)/"demo.zip"
            def cli(*args):
                return subprocess.run([sys.executable,"-B",str(ROOT/"linker.py"),*map(str,args)],
                                      capture_output=True,text=True)
            for i in range(2):
                ok=cli(*EXAMPLES,"--base","0x101","-o",archive)
                self.assertEqual(ok.returncode,0,ok.stderr)
                if i==0: first=archive.read_bytes()
                else: self.assertEqual(archive.read_bytes(),first)
            with zipfile.ZipFile(archive) as z:
                self.assertEqual(z.read("image.bin"),GOLD)
                self.assertEqual(json.loads(z.read("map.json"))["base"],257)
            bad=Path(folder)/"broken.json";bad.write_text('{"object":"a","object":"b"}')
            result=cli(bad,"-o",archive)
            self.assertEqual(result.returncode,2)
            self.assertIn("duplicate JSON key",result.stderr)
            self.assertEqual(archive.read_bytes(),first)
            result=cli(*EXAMPLES,"--base","0x10000","-o",archive)
            self.assertEqual(result.returncode,2)
            self.assertIn("overflow",result.stderr)
            self.assertEqual(archive.read_bytes(),first)
            result=cli(bad,"-o",bad)
            self.assertEqual(result.returncode,2)
            self.assertEqual(bad.read_text(),'{"object":"a","object":"b"}')


if __name__ == "__main__":
    unittest.main()
