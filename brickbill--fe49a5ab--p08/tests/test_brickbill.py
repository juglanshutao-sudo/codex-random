import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples"
MATRIX = "0 0 0 1 0 0 0 1 0 0 0 1"


def ref(color, name):
    return f"1 {color} {MATRIX} {name}\n"


def run(model, *args, catalog=EX/"dock-parts.txt"):
    return subprocess.run([sys.executable, "-B", str(ROOT/"brickbill.py"), str(model),
                           "--catalog", str(catalog), *map(str,args)], capture_output=True, text=True)


class BrickbillTests(unittest.TestCase):
    def test_stock_colors_paths(self):
        proc = run(EX/"dock.mpd","--stock",EX/"dock-stock.csv","--trace","3004.dat")
        self.assertEqual(proc.returncode,0,proc.stderr)
        report = json.loads(proc.stdout)
        self.assertEqual(report["total"],6)
        self.assertEqual([p["to_buy"] for p in report["parts"]],[1,0,0])
        occurrences = [(p["color"],tuple(n for _,n in p["path"])) for p in report["occurrences"]]
        self.assertEqual(occurrences,[("4",(3,6,10)),("4",(3,7,10)),("1",(4,6,10)),("1",(4,7,10))])
        self.assertEqual(sum(x["instances"] for x in report["assemblies"]),6)

    def test_real_model_reopen_csv(self):
        with tempfile.TemporaryDirectory() as d:
            output = Path(d)/"bill.csv"
            args = ("--format","csv","-o",output)
            proc = run(EX/"6801-1.mpd",*args,catalog=EX/"6801-parts.txt")
            self.assertEqual(proc.returncode,0,proc.stderr)
            with output.open() as f:
                data = list(csv.DictReader(f))
            self.assertEqual(sum(int(row["required"]) for row in data),28)
            self.assertEqual(len(data),23)
            self.assertEqual({r["part"]:r["required"] for r in data if r["part"] in ("3839a.dat","3820.dat")},
                             {"3820.dat":"2","3839a.dat":"3"})

    def test_errors_preserve_previous_export(self):
        for child, error in (("MAIN.LDR","recursive"),("typo.ldr","missing submodel"),("typo.dat","absent from catalogue")):
            with self.subTest(child=child), tempfile.TemporaryDirectory() as d:
                path, output = Path(d)/"bad.mpd", Path(d)/"export.csv"
                path.write_text("0 FILE main.ldr\n"+ref(4,"sub.ldr")+"0 FILE sub.ldr\n"+ref(4,child))
                output.write_text("original")
                proc = run(path,"-o",output)
                self.assertEqual(proc.returncode,2)
                self.assertIn("main.ldr:2 > sub.ldr:4",proc.stderr)
                self.assertIn(error,proc.stderr)
                self.assertEqual(output.read_text(),"original")
                self.assertEqual(proc.stdout,"")

    def test_inherited_color_and_root(self):
        args = (EX/"dock.mpd","--root","Foot.Ldr")
        self.assertIn("--root-color", run(*args).stderr)
        data = json.loads(run(*args,"--root-color","0x2aAbBcC").stdout)
        self.assertEqual(data["parts"][0]["color"],"0x2AABBCC")

    def test_embedded_physical_part_and_data_and_trailer(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"model.mpd"
            path.write_text("0 FILE caption Main.ldr\n"+ref(4,"3004.dat")+"0 !DATA fig.png\n0 !: eQ==\n"
                            +"0 FILE 3004.dat\n0 !LDRAW_ORG Unofficial_Part\n"+ref(16,"s/stud.dat")
                            +"0 NOFILE\n"+ref(4,"trailer.ldr"))
            data = json.loads(run(path).stdout)
            self.assertEqual(data["total"],1)

    def test_export_cannot_replace_a_catalog_part(self):
        with tempfile.TemporaryDirectory() as scratch:
            directory = Path(scratch)
            model = directory/"model.ldr"
            model.write_text(ref(4,"leaf.dat"))
            catalog = directory/"parts"
            catalog.mkdir()
            part = catalog/"leaf.dat"
            part.write_text("0 Known physical part\n")
            previous = part.read_bytes()
            result = run(model, "-o", part, catalog=catalog)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertEqual(part.read_bytes(), previous)
            self.assertEqual(run(model, "-o", directory/"bill.json", catalog=catalog).returncode, 0)

    def test_invalid_reference_and_source_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"model.ldr"
            path.write_text("1 4 inf "+MATRIX+" 3004.dat\n")
            self.assertIn("invalid type-1",run(path).stderr)
            self.assertIn("different from",run(path,"-o",path).stderr)

if __name__ == "__main__":
    unittest.main()
