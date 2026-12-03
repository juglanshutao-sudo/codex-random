"""实际运行 CLI，读取 SVG 和 JSON；复核绘图单位、范围与舍入。"""
from decimal import Decimal
from fractions import Fraction as F
import json
import math
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree as ET

from audit import audit,decode


def line(axis, scale):
    endpoint = str(8*scale)
    last = [endpoint,"0"] if axis == "x" else ["0",endpoint]
    return dict(unit="u",segments=[[[0,0],[0,0],[0,0],last]],
                stations=["0",str(scale),endpoint,str(9*scale)],tolerance=str(scale/256))


def export(source,budget=4096):
    with TemporaryDirectory() as folder:
        root = Path(folder)
        src,svg,receipt,proof = [root/name for name in ["in.json","out.svg","receipt.json","proof.json"]]
        src.write_text(json.dumps(source))
        subprocess.run([sys.executable,"-B","cord.py",src,"--svg",svg,"--json",receipt,"--proof",proof,"--budget",str(budget)],
                       check=True,capture_output=True)
        report = decode(receipt.read_bytes())
        audit(src.read_bytes(),report,decode(proof.read_bytes()))
        dom = ET.parse(svg)
        commands = dom.find("{*}path").get("d")
        coords = list(map(float,re.findall(r"[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?",commands)))
        marks = [[float(z.get(k)) for k in ("cx","cy")] for z in dom.findall("{*}circle")]
        boxes = [[float(z.get(k)) for k in ("x","y","width","height")] for z in dom.findall("{*}rect")]
        numbered = [[float(z.get(k)) for k in ("x","y")]+[int(z.text)]
                    for z in dom.findall("{*}text") if z.get("font-size")=="12"]
        return dict(path=commands,coords=coords,marks=marks,boxes=boxes,numbered=numbered,
                    status=[s["status"] for s in report["stations"]])


class SvgCoordinates(unittest.TestCase):
    def test_nonuniform_axis_scales(self):
        for axis in ["x","y"]:
            if axis=="x":
                marks = [[35,60],[112.5,60],[655,60]]
            else:
                marks = [[35,60],[35,111.25],[35,470]]
            for k in [F(1,10**80),F(1,10**28),F(1),F(10**28),F(10**80)]:
                with self.subTest(axis=axis,k=k):
                    saved = export(line(axis,k))
                    self.assertEqual(saved["marks"],marks)
                    self.assertEqual(saved["coords"],marks[0]*3+marks[-1])
                    self.assertEqual(saved["status"],["certified"]*3+["out_of_range"])

    def test_full_point_centered(self):
        # 大绝对坐标及同一点上的多个站距均应保持可见。
        for point in [[0,0],["9e99","-7e99"]]:
            saved = export(dict(unit="u",segments=[[point]*4],stations=[0,0,1],tolerance=1))
            self.assertEqual(saved["marks"],[[345,265],[345,265]])
            self.assertEqual(saved["coords"],[345,265]*4)
            self.assertEqual(saved["status"],["certified","certified","out_of_range"])

    def test_large_translation_tiny_span(self):
        base = "1"+"0"*72
        path = [[base,"-9e99"]]*3+[[base+".000000008","-9e99"]]
        saved = export(dict(unit="u",segments=[path],stations=["0","1e-9","8e-9"],tolerance="1e-12"))
        self.assertEqual(saved["marks"],[[35,60],[112.5,60],[655,60]])

    def test_nearly_flat_reliable_rounding(self):
        # y 跨度约 10^-80，画布上的偏移小于一个浮点 ulp。
        data = dict(unit="u",segments=[[[0,0],[1,"1e-80"],[2,"1e-80"],[3,0]]],
                    stations=[0,1],tolerance="1/1000")
        saved = export(data)
        self.assertEqual(saved["coords"][:2],[35,60])
        self.assertEqual(saved["coords"][-2:],[655,60])
        exact_y = F(60)+F(620,3*10**80)
        # Detect nonfinite coordinates, check true deviation of quantized controls.
        for coord in saved["coords"]:
            self.assertTrue(math.isfinite(coord))
        printed = F(Decimal(saved["path"].split("C")[1].split()[0].split(",")[1]))
        self.assertLess(abs(exact_y-printed),F(51,10**10))
        self.assertTrue(all(saved["coords"][i]==60 for i in [1,3,5,7]))
