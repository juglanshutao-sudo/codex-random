import csv
import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from osgeo import gdal, osr
import numpy as np

from cover import account, area_weights, compare_grids

HERE = Path(__file__).resolve().parent
T = (100, 10, 2, 300, 1, -10)


def raster(values, gt=T, epsg=6933, nodata=None, mask=None, kind=gdal.GDT_Int16):
    a = np.asarray(values)
    h, w = a.shape
    ds = gdal.GetDriverByName("MEM").Create("", w, h, 1, kind)
    srs = osr.SpatialReference()
    srs.ImportFromEPSG(epsg)
    srs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    ds.SetSpatialRef(srs)
    ds.SetGeoTransform(gt)
    band = ds.GetRasterBand(1)
    band.WriteArray(a)
    if nodata is not None:
        band.SetNoDataValue(nodata)
    if mask is not None:
        band.CreateMaskBand(0)
        band.GetMaskBand().WriteArray(np.asarray(mask, dtype='u1')*255)
    return ds


class CoverTest(unittest.TestCase):
    def test_mask_partitions_and_rotated_area(self):
        a = raster([[0,1,2],[-1,7,4]], nodata=-1, mask=[[1,1,0],[1,1,1]])
        b = raster([[0,-1,3],[-1,4,4]], nodata=-1)
        totals, where, masks, method, _, _ = account(a,b,1)
        self.assertEqual([x.pixels for x in masks], [1,1,1,3])
        self.assertEqual([x.area for x in masks], [102,102,102,306])
        self.assertEqual(where, {(0,0):(0,0),(7,4):(1,1),(4,4):(1,2)})
        self.assertEqual(method,"projected_map_plane")

    def test_only_one_year_is_observed(self):
        from cover import write_reports
        a = raster([[3,-1,0],[-1,-1,-1]], nodata=-1)
        b = raster([[-1,7,-1],[8,-1,7]], nodata=-1)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            meta = write_reports(root,a,b,tile=1)
            with (root/"unpaired.csv").open() as stream:
                rows={(r["coverage"],int(r["class"])):r for r in csv.DictReader(stream)}
            self.assertEqual(len(rows),4)
            self.assertEqual(rows["before_only",0]["witness_col"],"2")
            self.assertEqual(rows["after_only",7]["pixels"],"2")
            self.assertEqual(rows["after_only",7]["witness_row"],"0")
            for side in ("before_only","after_only"):
                subset=[r for (name,_),r in rows.items() if name==side]
                self.assertEqual(sum(float(r["area_m2"]) for r in subset),
                                 meta["coverage"][side]["area_m2"])
            self.assertEqual(meta["observed_pairs"],0)
            self.assertEqual(len((root/"transitions.csv").read_text().splitlines()),1)

    def test_global_area_and_polar_pixel(self):
        ds = raster([[1]], (0,1,0,90,0,-1),4326)
        srs = ds.GetSpatialRef()
        rows, _ = area_weights(ds.GetGeoTransform(), srs, 180, 360)
        a, b = srs.GetSemiMajor(), srs.GetSemiMinor()
        e = math.sqrt(1-(b/a)**2)
        exact = 2*math.pi*(a*a+b*b*math.atanh(e)/e)
        self.assertAlmostEqual(rows.sum()/exact,1, places=13)
        polar, _ = area_weights((0,1e-6,0,90,0,-1e-6),srs,1,1)
        self.assertGreater(polar[0,0],0)

    def test_authority_axis_vrt_and_mismatched_pair(self):
        # Exactly the spatial metadata reported by independent review A05.
        with tempfile.TemporaryDirectory() as tmp:
            srs = osr.SpatialReference()
            srs.ImportFromEPSG(4326)
            path = str(Path(tmp)/"latitude_first.vrt")
            ds = gdal.GetDriverByName("VRT").Create(path,2,1,1,gdal.GDT_Byte)
            ds.SetSpatialRef(srs)
            ds.SetGeoTransform((60,1,0,10,0,1))
            ds = None
            ds = gdal.Open(path)
            areas, _ = area_weights(ds.GetGeoTransform(),ds.GetSpatialRef(),1,2)
            self.assertAlmostEqual(areas[0,0],6123140878.745708,places=4)
            self.assertLess(areas[0,1],areas[0,0])
            traditional = raster([[0],[0]],(10,1,0,60,0,1),4326)
            conventional, _ = area_weights(traditional.GetGeoTransform(),traditional.GetSpatialRef(),2,1)
            np.testing.assert_equal(areas.T,conventional)
            self.assertAlmostEqual(account(ds,ds,tile=1)[0][0,0].area,conventional.sum(),places=4)
            with self.assertRaisesRegex(ValueError, "dimensions or coordinate"):
                account(ds,raster([[0,0]],ds.GetGeoTransform(),4326))

    def test_misregistration_and_geo_rotation(self):
        base = raster([[1,2]])
        with self.assertRaisesRegex(ValueError,"alignment"):
            compare_grids(base,raster([[2,4]],(105,10,2,300,1,-10)))
        with self.assertRaisesRegex(ValueError,"aligned"):
            account(raster([[1]],epsg=4326),raster([[2]],epsg=4326))

    def test_signed_unsigned_exact(self):
        v = 2**63+17
        a = raster(np.array([[v]],dtype='uint64'),kind=gdal.GDT_UInt64)
        b = raster([[-123]])
        self.assertEqual(list(account(a,b)[0]),[(v,-123)])

    def test_real_report_csv_and_repeated_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            dst=Path(tmp)/"report"
            args=[sys.executable,str(HERE/"cover.py"),str(HERE/"sample/2020.tif"),str(HERE/"sample/2021.tif"),str(dst),"--tile","13"]
            result=subprocess.run(args,capture_output=True)
            self.assertEqual(result.returncode,0,result.stderr)
            audit=json.loads((dst/"audit.json").read_text())
            self.assertEqual((audit["observed_pairs"],audit["changed_pixels"]), (17,2537))
            a,b=[gdal.Open(str(HERE/f"sample/{year}.tif")).ReadAsArray() for year in (2020,2021)]
            with (dst/"transitions.csv").open() as f:
                for row in csv.DictReader(f):
                    mask=(a==int(row["before"])) & (b==int(row["after"]))
                    expected=tuple(np.argwhere(mask)[0])
                    self.assertEqual((int(row["witness_row"]),int(row["witness_col"])),expected)
                    self.assertEqual(int(row["pixels"]),mask.sum())
            with (dst/"balance.csv").open() as f:
                rows=list(csv.DictReader(f))
            self.assertAlmostEqual(sum(float(r["net_m2"]) for r in rows),0,places=7)
            self.assertNotEqual(subprocess.run(args,capture_output=True).returncode,0)
