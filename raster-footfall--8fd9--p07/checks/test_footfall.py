import contextlib
from fractions import Fraction as F
import io
import json
from pathlib import Path
import random
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from footfall import Grid, InputError, cli

EX = ROOT / "examples"


class FootfallTests(unittest.TestCase):
    def setUp(self):
        self.rot = Grid.load(EX/"tilted.pgw", (24,16))
        self.geo = Grid.load(EX/"egm96.tfw", (12,8))
        tmp = tempfile.TemporaryDirectory(dir=ROOT)
        self.addCleanup(tmp.cleanup)
        self.world = Path(tmp.name)/"sheet.wld"

    def load(self, text, size=(1,1)):
        self.world.write_text(text)
        return Grid.load(self.world, size)

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli(list(map(str,args)))
        return code, json.loads(out.getvalue()) if out.getvalue() else None, err.getvalue()

    def test_sheared_parallelogram(self):
        report = self.rot.inspect()
        self.assertEqual(report["gdal_geotransform"], [399998.25,3,0.5,3800000.5,1,-2])
        self.assertEqual(report["bounds_xy"],[399998.25,3799968.5,400078.25,3800024.5])
        corners = self.rot.corners()
        twice_area = sum(x*y2-x2*y for (x,y),(x2,y2) in zip(corners,corners[1:]+corners[:1]))
        self.assertEqual(abs(twice_area)/2,6.5*24*16)
        self.assertFalse(self.rot.hit(*self.rot.locate(399999,3800020))["inside"])

    def test_serialized_coordinates_preserve_cell_ownership(self):
        self.world.write_text("0.7305077563724\n0.0018297406152\n-0.00206412533\n"
                              "-0.73076538942167\n356789.2257384911\n4621567.7815643787\n")
        args = ["--size", "2900", "2200", "--world", self.world]
        _, info, _ = self.run_cli(*args, "inspect")
        for label, expected in [("UL", [0, 0]), ("UR", None), ("LR", None), ("LL", None)]:
            with self.subTest(label=label):
                _, hit, _ = self.run_cli(*args, "locate", *info["outer_corners_xy_decimal"][label])
                self.assertEqual(hit["cell_col_row"], expected)
        for col, expected in [("400.49999999999999", [400, 131]), ("400.5", [401, 131]),
                              ("400.50000000000001", [401, 131])]:
            _, proj, _ = self.run_cli(*args, "pixel", col, "130.5")
            _, hit, _ = self.run_cli(*args, "locate", *proj["xy_decimal"])
            self.assertEqual(hit["cell_col_row"], expected)

    def test_window_worldfile_handoff_roundtrips_rotated_pixel_centers(self):
        args = ["--image", EX/"tilted.png"] if shutil.which("gdalinfo") else ["--size", "24", "16", "--world", EX/"tilted.pgw"]
        result = subprocess.run([sys.executable, str(ROOT/"footfall.py"), *map(str,args),
                                 "window", "3", "2", "7", "5"], text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.world.write_text(result.stdout)
        subset = Grid.load(self.world, (7, 5))
        for col, row in [(0, 0), (6, 4), (-F(1, 2), -F(1, 2))]:
            self.assertEqual(subset.xy(col, row), self.rot.xy(col + 3, row + 2))
        for window in [(22, 0, 3, 4), (0, -1, 1, 1), (1, 1, 0, 2)]:
            cmd = [sys.executable, str(ROOT/"footfall.py"), *map(str,args), "window", *map(str,window)]
            rejected = subprocess.run(cmd, text=True, capture_output=True)
            self.assertEqual(rejected.returncode, 2)
            self.assertEqual(rejected.stdout, "")

    def test_cropped_files_reopen_at_extreme_supported_scales(self):
        for scale, shift in [("1e-100", 1), ("9e100", 20)]:
            with self.subTest(scale=scale):
                self.world.write_text(f"{scale}\n0\n0\n-{scale}\n0\n0\n")
                parent = Grid.load(self.world, (40, 40))
                result = subprocess.run(
                    [sys.executable, str(ROOT / "footfall.py"), "--size", "40", "40",
                     "--world", str(self.world), "window", str(shift), str(shift), "2", "2"],
                    text=True, capture_output=True, check=True)
                self.world.write_text(result.stdout)
                child = Grid.load(self.world, (2, 2))
                self.assertEqual(child.xy(1, 1), parent.xy(shift + 1, shift + 1))

    def test_half_open_edges_exact(self):
        for col, row, cell in [
            ("-0.5","-0.5",[0,0]), ("0.5","1.5",[1,2]),
            ("-0.500000000000001","0",None), ("23.499999999999999","0",[23,0]),
            ("23.5","0",None), ("0","15.5",None)
        ]:
            point = self.rot.xy(F(col), F(row))
            recovered = self.rot.locate(*point)
            self.assertEqual(self.rot.hit(*recovered)["cell_col_row"],cell)

    def test_single_pixel_and_south_up(self):
        grid = self.load("0\n-2\n3\n0\n14\n10")
        self.assertEqual(grid.corners(),[(12.5,11),(12.5,9),(15.5,9),(15.5,11)])
        ring = grid.geojson("OGC:CRS84")["geometry"]["coordinates"][0]
        self.assertEqual(ring[-1], ring[0])
        self.assertEqual(ring[:4],grid.corners())

    def test_different_world_scales_same_condition(self):
        for scale in ["1e-60","1e-4","1e40"]:
            grid = self.load(f"{scale}\n0\n0\n-{scale}\n0\n0")
            self.assertEqual(grid.condition,1)
            self.assertEqual(grid.locate(*grid.xy(F(2,3),F(7,11))), (F(2,3),F(7,11)))

    def test_invalid_and_unrepresentable_inputs(self):
        for data in ["1\n2", "1\n0\n0\n0\n0\n0", "1\n1\n1\n1.00000000000001\n0\n0",
                     "NaN\n0\n0\n1\n0\n0","inf\n0\n0\n1\n0\n0",
                     "1\n0\n0\n1\n1e90\n0", "1e9999\n0\n0\n1\n0\n0"]:
            with self.subTest(data=data), self.assertRaises(InputError):
                self.load(data)
        with self.assertRaises(InputError):
            Grid.load(EX/"egm96.tfw", (0,7))

    def test_geojson_axis_winding_and_limits(self):
        ring = self.geo.geojson("EPSG:4326")["geometry"]["coordinates"][0]
        self.assertEqual(ring[0],(107.875,32.125))
        self.assertEqual(ring[1],(107.875,30.125))
        for grid, crs in [(self.rot,"EPSG:3857"), (self.geo,"未指定"), (self.rot,"EPSG:4326")]:
            with self.assertRaises(InputError):
                grid.geojson(crs)
        with self.assertRaises(InputError):
            self.load("1\n0\n0\n-1\n179\n0",(6,1)).geojson("OGC:CRS84")

    def test_random_affines_and_ties(self):
        rng = random.Random(836)
        checked = 0
        for _ in range(120):
            a,d,b,e = [F(rng.randrange(-100,100),13) for _ in range(4)]
            if a*e == b*d:
                continue
            grid = Grid(128,64,a,d,b,e,F(90712),F(-66100))
            i,j = rng.randrange(127),rng.randrange(63)
            original = (F(2*i+1,2), F(2*j+1,2))
            recovered = grid.locate(*grid.xy(*original))
            self.assertEqual(recovered, original)
            self.assertEqual(grid.hit(*recovered)["cell_col_row"], [i+1,j+1])
            checked += 1
        self.assertGreater(checked,110)

    def test_cli_and_negative_scientific_argument(self):
        args = ["--size","12","8","--world",EX/"egm96.tfw"]
        code, out, err = self.run_cli(*args,"pixel","-2e-1","2.5")
        self.assertEqual((code,err), (0,""))
        self.assertEqual(out["cell_col_row"], [0,3])
        self.assertEqual(out["xy"], [107.95,31.375])
        code, out, err = self.run_cli(*args,"locate","invalid","9")
        self.assertEqual((code,out), (2,None))
        self.assertIn("有限",err)

    @unittest.skipUnless(shutil.which("gdalinfo"), "gdalinfo 未安装")
    def test_image_dimensions_and_sidecar_conflict(self):
        folder = self.world.parent
        shutil.copy(EX/"egm96.tif",folder/"sheet.tif")
        shutil.copy(EX/"egm96.tfw",folder/"sheet.TFW")
        code, out, _ = self.run_cli("--image", folder/"sheet.tif","inspect")
        self.assertEqual(code,0)
        self.assertEqual(out["size"], [12,8])
        self.assertEqual(out["gdal_effective_max_corner_delta_native"],0)
        self.world.write_text("1\n0\n0\n-1\n0\n0")
        code, _, err = self.run_cli("--image",folder/"sheet.tif","inspect")
        self.assertEqual(code,2)
        self.assertIn("--world",err)
        code, out, _ = self.run_cli("--image",folder/"sheet.tif","--world",self.world,"inspect")
        self.assertEqual(code,0)
        self.assertGreater(out["gdal_effective_max_corner_delta_native"], 100)

    def test_query_stdlib_only_entry(self):
        result = subprocess.run([sys.executable, str(ROOT/"footfall.py"),"--size","24","16",
                                 "--world",str(EX/"tilted.pgw"),"locate","400004","3799997"],
                                capture_output=True,text=True,check=True)
        self.assertEqual(json.loads(result.stdout)["cell_col_row"],[1,2])
