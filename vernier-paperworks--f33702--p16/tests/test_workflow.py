import csv
from fractions import Fraction as F
import io
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree as ET

import fitz
from model import Kit, forward, inverse

ROOT = Path(__file__).resolve().parents[1]


def cli(*args, ok=True):
    call = subprocess.run([sys.executable, "-B", str(ROOT/"vernier.py"), *map(str,args)],
                          capture_output=True,text=True)
    if ok and call.returncode:
        raise AssertionError(call.stderr)
    return call


class Lessons(unittest.TestCase):
    def test_two_independent_readings(self):
        # Fairfield figure 3 and Mitutoyo Quick Guide PG18 both use 0.05 mm resolution.
        k = Kit("direct",F(1),20,25)
        for coarse,j,expected in [(9,3,F("9.15")),(4,15,F("4.75"))]:
            result = inverse(k,[(j,coarse+j)],F(0))
            self.assertEqual(result["intervals_mm"],[(expected,expected)])
            self.assertEqual(forward(k,expected,F(0))["matches"][0]["j"],j)

    def test_grid_boundaries_both_directions(self):
        # Expected indices follow whole-part arithmetic; independent of slider_offset.
        for direction in ("direct","retrograde"):
            for n in (2,3,7,10,20):
                k = Kit(direction,F(3,2),n,5)
                for s in range(n*k.travel_steps+1):
                    coarse,phase = divmod(s,n)
                    x = F(3*s,2*n)
                    js = [phase] if phase else [0,n]
                    if direction=="direct":
                        pairs = [(j,coarse+j-(1 if j==n else 0)) for j in js]
                    else:
                        pairs = [(j,coarse-j-(1 if j==n else 0)) for j in js]
                    actual = forward(k,x,F(0))
                    self.assertEqual([(v["j"],v["m"]) for v in actual["matches"]],pairs)
                    self.assertEqual(inverse(k,pairs,F(0))["intervals_mm"],[(x,x)])

    def test_physical_sheet_and_save_cycle(self):
        for mode in ("direct","retrograde"):
            with self.subTest(mode=mode), TemporaryDirectory() as root:
                base = Path(root)
                source, out, again = base/"lesson.json",base/"export",base/"reopened"
                cli("new",source,"--direction",mode,"--at","18.5","--tolerance","0")
                cli("export",source,"--out",out)
                cli("export",out/"session.json","--out",again)
                self.assertEqual({p.name:p.read_bytes() for p in out.iterdir()},
                                 {p.name:p.read_bytes() for p in again.iterdir()})
                j,m = (7,10) if mode=="direct" else (7,-4)
                solved = json.loads(cli("solve",source,"--mark",f"{j}:{m}").stdout)
                self.assertEqual(solved["intervals_mm"],[["37/2","37/2"]])
                rows = list(csv.DictReader(io.StringIO((out/"marks.csv").read_text())))
                self.assertEqual([(int(r["j"]),int(r["m"])) for r in rows if r["matches"]=="True"],[(j,m)])
                svg = ET.parse(out/"kit.svg").getroot()
                self.assertEqual((svg.get("width"),svg.get("height"),svg.get("viewBox")),
                                 ("210mm","297mm","0 0 210 297"))
                def coord(identifier, attr):
                    return float(svg.find(f".//*[@id='{identifier}']").get(attr))
                self.assertEqual(coord("gauge-x","x2")-coord("gauge-x","x1"),50)
                self.assertEqual(coord("gauge-y","y1")-coord("gauge-y","y2"),20)
                expected = 4.5 if mode=="direct" else -5.5
                svg_slider = [coord("slider-"+str(i),"x1") for i in range(11)]
                self.assertEqual([b-a for a,b in zip(svg_slider,svg_slider[1:])],[expected]*10)
                # Read actual PDF drawing operators through MuPDF. No SVG IDs or exporter constants.
                with fitz.open(out/"kit.pdf") as doc:
                    self.assertEqual(len(doc),1)
                    page = doc[0]
                    self.assertAlmostEqual(page.rect.width*25.4/72,210,places=3)
                    self.assertAlmostEqual(page.rect.height*25.4/72,297,places=3)
                    lines = []
                    for path in page.get_drawings():
                        for part in path["items"]:
                            if part[0]=="l":
                                a,b = part[1:3]
                                lines.append(tuple(round(z*25.4/72,3) for z in (a.x,a.y,b.x,b.y)))
                    self.assertIn((20,267,70,267),lines)
                    self.assertIn((20,267,20,247),lines)
                    xs = [a for a,b,c,d in lines if a==c and b==135 and d in (139,142)]
                    self.assertEqual(len(xs),11)
                    self.assertEqual([b-a for a,b in zip(xs,xs[1:])],[expected]*10)
                    mx = [a for a,b,c,d in lines if a==c and b==94 and d in (87,90)]
                    self.assertEqual(len(mx),28 if mode=="direct" else 30)
                    self.assertEqual([b-a for a,b in zip(mx,mx[1:])],[5]*(len(mx)-1))
                    self.assertIn("Print at actual size",page.get_text())
                # Export actual assembled SVG and confirm observed marks share the same x coordinate.
                joined = ET.parse(out/"assembly.svg").getroot()
                self.assertEqual(joined.find(f".//*[@id='main-{m}']").get("x1"),
                                 joined.find(f".//*[@id='slider-{j}']").get("x1"))

    def test_long_decimal_persistence_and_v1_reopen(self):
        with TemporaryDirectory() as tmp:
            base = Path(tmp)
            source, out, copy = base/'lesson.json', base/'out', base/'copy'
            cli('new',source,'--pitch','1.123456789013','--at','0.123456789013',
                '--tolerance','0.000000000001')
            read = json.loads(cli('read',source,'--json').stdout)
            self.assertEqual(F(read['displacement_mm']),F('0.123456789013'))
            self.assertEqual(F(read['tolerance_mm']),F('0.000000000001'))
            data = json.loads(source.read_text())
            self.assertEqual(F(data['pitch_mm']), F('1.123456789013'))
            # Older exports stored exact canonical fractions even when a decimal was entered.
            for field in ('pitch_mm','displacement_mm','tolerance_mm'):
                data[field] = str(F(data[field]))
            source.write_text(json.dumps(data))
            cli('export',source,'--at','5.123456789013','--tolerance','0.012345678901','--out',out)
            cli('export',out/'session.json','--out',copy)
            self.assertEqual({p.name:p.read_bytes() for p in out.iterdir()},
                             {p.name:p.read_bytes() for p in copy.iterdir()})
            for fraction in ['1/1000000000001','1/'+('1'*5000)]:
                data['tolerance_mm'] = fraction
                source.write_text(json.dumps(data))
                self.assertEqual(cli('read',source,ok=False).returncode,2)

    def test_bad_data_and_no_clobber(self):
        with TemporaryDirectory() as root:
            d = Path(root)
            file = d/"lesson.json"
            cli("new",file)
            original = file.read_bytes()
            self.assertNotEqual(cli("new",file,ok=False).returncode,0)
            self.assertEqual(file.read_bytes(),original)
            self.assertNotEqual(cli("read",file,"--at","105",ok=False).returncode,0)
            self.assertNotEqual(cli("solve",file,"--mark","11",ok=False).returncode,0)
            self.assertNotEqual(cli("export",file,"--out",d,ok=False).returncode,0)
            self.assertFalse((d/"kit.pdf").exists())
            bad = d/"bad.json"
            bad.write_text('{"format":"old"}')
            self.assertNotEqual(cli("read",bad,ok=False).returncode,0)
