import itertools
import json
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from spike import orbit
from tile import Motion, analyze, apply, compare, images, read_tile, verify


class TileTests(unittest.TestCase):
    def test_binary_oracles(self):
        for w, h, classes in [(1, 1, 2), (4, 1, 6), (3, 2, 13), (3, 3, 26)]:
            representatives = set()
            for bits in itertools.product("AB", repeat=w*h):
                rows = tuple("".join(bits[i:i+w]) for i in range(0, w*h, w))
                oracle = orbit(rows)
                result = analyze(rows)
                canonical = tuple(result["canonical"])
                representatives.add(canonical)
                self.assertEqual(canonical, min(oracle))
                self.assertEqual(result["orbit_size"], len(oracle))
                self.assertEqual(apply(rows, Motion(**result["to_canonical"])), canonical)
                self.assertEqual(result["group_order"], len(oracle)*result["stabilizer_order"])
                self.assertEqual(len(result["stabilizer"]), result["stabilizer_order"])
                for motion in result["stabilizer"]:
                    self.assertEqual(apply(rows, Motion(**motion)), rows)
            self.assertEqual(len(representatives), classes)

    def test_effective_action_on_labeled_cells(self):
        for rows, expected in [(("A",), 1), (("AB",), 2), (("AB", "CD"), 8),
                               (("ABC", "DEF"), 12), (("A","B","C","D"), 8),
                               (("ABC","DEF","GHI"), 72)]:
            permutations = [tile for _, tile in images(rows)]
            self.assertEqual(set(permutations), orbit(rows))
            self.assertEqual(len(permutations), expected)
            self.assertEqual(len(set(permutations)), expected)
        checker = analyze(("AB","BA"))
        self.assertEqual((checker["group_order"],checker["formal_motion_count"],
                          checker["stabilizer_order"]), (8,32,4))

    def test_coordinates_and_comparison(self):
        tile = ("ABC","DEF","GHI")
        self.assertEqual(apply(tile, Motion("r90",1,2)), ("EBH","FCI","DAG"))
        self.assertEqual(apply(tile, Motion("diag",0,0)), ("ADG","BEH","CFI"))
        for expected in orbit(tile):
            self.assertTrue(verify(tile,expected,compare(tile,expected)))
        self.assertFalse(verify(tile,tile,{"equivalent": True,"witness":{"op":"r90","dx":1,"dy":2}}))
        rect = ("ABC","DEF")
        self.assertEqual(compare(rect,("AD","BE","CF"))["reason"], "shape")
        with self.assertRaises(ValueError):
            apply(rect, Motion("diag",0,0))

    def test_examples_and_tampering(self):
        a, b, c = (read_tile(Path("examples", name+".tile"))
                   for name in ("medallion", "turned", "counterfeit"))
        self.assertEqual(Counter("".join(a)), Counter("".join(c)))
        self.assertEqual(analyze(read_tile(Path("examples/diagonal.tile"))),
                         json.loads(Path("evidence/diagonal.json").read_text()))
        for other, name, equivalent in [(b, "match", True), (c, "difference", False)]:
            report = compare(a,other)
            self.assertEqual(report, json.loads(Path("evidence",name+".json").read_text()))
            self.assertEqual(report["equivalent"], equivalent)
            self.assertTrue(verify(a,other,report))
        report = compare(a,c)
        report["first_difference"]["x"] = float(report["first_difference"]["x"])
        self.assertFalse(verify(a,c,report))

    def test_cli_files(self):
        def cli(*args):
            return subprocess.run([sys.executable, "-B", "tile.py", *map(str,args)],
                                  capture_output=True, text=True)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp, "tile")
            for data in ["", "A\n\n", "a\nbb", "A B", "雪", "A"*65, "X\n"*65]:
                path.write_text(data)
                result = cli("analyze",path)
                self.assertEqual((result.returncode,result.stdout), (2,""))
                self.assertNotIn("Traceback",result.stderr)
            path.write_bytes(b"AB\r\nBA\r\n")
            self.assertEqual(json.loads(cli("analyze",path).stdout)["orbit_size"], 2)
            a, b = "examples/medallion.tile", "examples/turned.tile"
            path.write_text(cli("compare",a,b).stdout)
            self.assertEqual(cli("verify",a,b,path).returncode, 0)
            self.assertEqual(cli("verify",a,a,path).returncode, 1)
            path.write_text('{"equivalent":false,"equivalent":true}')
            self.assertEqual(cli("verify",a,b,path).returncode, 2)
            self.assertEqual(cli("apply",a,"r90",2,3).stdout, Path(b).read_text())


if __name__ == "__main__":
    unittest.main()
