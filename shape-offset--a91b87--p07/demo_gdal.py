"""Independent interoperability oracle. Run with Python's osgeo bindings."""
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile

from osgeo import gdal, ogr

ROOT = Path(__file__).resolve().parent


def cli(*args, code):
    proc = subprocess.run([sys.executable, '-B', str(ROOT / 'shape_offset.py'), *map(str, args)],
                          text=True, capture_output=True)
    assert proc.returncode == code, (proc.stdout, proc.stderr)
    return json.loads(proc.stdout)


def feature_label(fid):
    return f'route-{fid:04}'


def make_routes(shp, n):
    with ogr.GetDriverByName('ESRI Shapefile').CreateDataSource(str(shp)) as ds:
        layer = ds.CreateLayer(shp.stem, geom_type=ogr.wkbMultiLineString)
        layer.CreateField(ogr.FieldDefn('route', ogr.OFTString))
        for i in range(n):
            feature = ogr.Feature(layer.GetLayerDefn())
            feature.SetField('route', feature_label(i))
            if i % 13:
                geom = ogr.Geometry(ogr.wkbMultiLineString)
                for p in range(1 + i % 3):
                    line = ogr.Geometry(ogr.wkbLineString)
                    for j in range(2 + i % 5):
                        line.AddPoint_2D(i + j, p * 10)
                    geom.AddGeometry(line)
                feature.SetGeometry(geom)
            assert layer.CreateFeature(feature) == 0


def read_features(shp, order):
    with ogr.Open(str(shp), 0) as ds:
        layer = ds.GetLayer(0)
        assert layer.TestCapability(ogr.OLCRandomRead)
        result = {}
        for i in order:
            feature = layer.GetFeature(i)
            geom = feature.GetGeometryRef()
            result[i] = (feature.GetField('route'), bytes(geom.ExportToWkb()) if geom else None)
            assert result[i][0] == feature_label(i)
            assert (result[i][1] is None) == (i % 13 == 0)
        return result


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run():
    ogr.UseExceptions()
    gdal.SetConfigOption('SHAPE_RESTORE_SHX', 'NO')
    with tempfile.TemporaryDirectory() as directory:
        folder = Path(directory)
        shp = folder / 'routes.shp'
        shx = shp.with_suffix('.shx')
        dbf = shp.with_suffix('.dbf')
        count = 1024
        make_routes(shp, count)
        original = shx.read_bytes()
        checksums = [sha(shp), sha(dbf)]
        order = list(range(count))
        random.Random(1707).shuffle(order)
        expected = read_features(shp, order)
        shx.unlink()
        missing = cli('audit', shp, code=1)
        assert missing['inspected_index']['status'] == 'missing'
        replay = cli('rebuild', shp, '--out', shx, code=0)
        assert shx.read_bytes() == original and replay['records'] == count
        assert read_features(shp, order) == expected
        damaged = bytearray(original)
        damaged[108:116] = original[100:108]
        shx.write_bytes(damaged)
        candidate = folder / 'candidate.shx'
        stale = cli('audit', shp, code=1)
        diffs = stale['inspected_index']['first_differences']
        assert [d['code'] for d in diffs] == ['offset_words', 'length_words']
        assert cli('rebuild', shp, '--out', candidate, code=0)['published']
        assert candidate.read_bytes() == original
        assert shx.read_bytes() == damaged
        assert cli('audit', shp, '--index', candidate, code=0)['inspected_index']['status'] == 'matching'
        assert [sha(shp), sha(dbf)] == checksums
        print(json.dumps(dict(gdal=gdal.VersionInfo('--version'), generated_features=count,
                              null_count=sum(v[1] is None for v in expected.values()), shuffled_FIDs_checked=count,
                              matched_geometry_WKB_and_attribute=True, shx_byte_equal_to_GDAL=True,
                              source_shp_sha256=checksums[0], unchanged_shp_and_dbf=True,
                              preserved_stale_shx=True, stale_diagnostics=diffs), indent=2))


if __name__ == '__main__':
    run()
