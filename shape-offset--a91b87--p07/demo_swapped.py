"""Observe a silent geometry/attribute mispairing caused by a plausible stale SHX."""
import json
from pathlib import Path
import tempfile

from osgeo import gdal, ogr
from demo_gdal import cli, sha


def point_dataset(shp):
    with ogr.GetDriverByName('ESRI Shapefile').CreateDataSource(str(shp)) as ds:
        layer = ds.CreateLayer(shp.stem, geom_type=ogr.wkbPoint)
        layer.CreateField(ogr.FieldDefn('station', ogr.OFTString))
        for i in range(4):
            feature = ogr.Feature(layer.GetLayerDefn())
            feature.SetField('station', 'ABCD'[i])
            point = ogr.Geometry(ogr.wkbPoint)
            point.AddPoint_2D(i * 10, i)
            feature.SetGeometry(point)
            assert layer.CreateFeature(feature) == 0


def read_station(shp, fid):
    with ogr.Open(str(shp), 0) as ds:
        feature = ds.GetLayer(0).GetFeature(fid)
        return [feature.GetField('station'), feature.GetGeometryRef().GetX()]


def run():
    ogr.UseExceptions()
    gdal.SetConfigOption('SHAPE_RESTORE_SHX', 'NO')
    with tempfile.TemporaryDirectory() as directory:
        shp = Path(directory) / 'stations.shp'
        shx = shp.with_suffix('.shx')
        dbf = shp.with_suffix('.dbf')
        point_dataset(shp)
        stable = (sha(shp), sha(dbf))
        original = shx.read_bytes()
        # Exchange only two valid SHX entries. Every shape is the same length.
        stale = original[:100] + original[124:132] + original[108:124] + original[100:108]
        shx.write_bytes(stale)
        before = read_station(shp, 0)
        assert before == ['A', 30.0]
        audit = cli('audit', shp, '--explain', code=1)
        differences = audit['inspected_index']['first_differences']
        for item, record, target in zip(differences, [1, 4], [4, 1], strict=True):
            assert item['record'] == record
            assert item['lands_in'] == dict(region='record_header', record=target, byte_in_region=0)
        candidate = shp.with_name('restored.shx')
        assert cli('rebuild', shp, '--out', candidate, code=0)['published']
        assert candidate.read_bytes() == original and shx.read_bytes() == stale
        # Install candidate in an isolated test directory only.
        shx.unlink()
        candidate.rename(shx)
        after = read_station(shp, 0)
        assert after == ['A', 0.0] and stable == (sha(shp), sha(dbf))
        print(json.dumps(dict(gdal=gdal.VersionInfo('--version'), fid=0, before_label_x=before,
                              restored_label_x=after, reported_misdirections=differences,
                              geometry_and_attributes_unchanged=True), indent=2))


if __name__ == '__main__':
    run()
