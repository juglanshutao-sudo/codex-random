"""Write two date fields through GDAL, reopen with GDAL, and compare an export."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from osgeo import gdal, ogr

gdal.UseExceptions()
APP = Path(__file__).resolve().parents[1] / 'fieldbook.py'
with TemporaryDirectory() as tmp:
    root = Path(tmp)
    dataset = ogr.GetDriverByName('ESRI Shapefile').CreateDataSource(str(root/'sites'))
    layer = dataset.CreateLayer('visits', geom_type=ogr.wkbNone)
    layer.CreateField(ogr.FieldDefn('VISITED', ogr.OFTDate))
    layer.CreateField(ogr.FieldDefn('SITE', ogr.OFTString))
    for site, day in [('Gully', None), ('Ridge', '1991/06/14')]:
        feature = ogr.Feature(layer.GetLayerDefn())
        feature.SetField('SITE', site)
        if day is not None:
            feature.SetField('VISITED', day)
        assert layer.CreateFeature(feature) == 0
    feature = layer = dataset = None
    path = root/'sites/visits.dbf'
    dataset = ogr.Open(str(path), 0)
    oracle = [f.GetField('VISITED') for f in dataset.GetLayer(0)]
    assert oracle == [None, '1991/06/14']
    dataset = None
    out = root/'transfer'
    result = json.loads(subprocess.check_output([sys.executable, APP, 'export', path, out]))
    raw = path.read_bytes()
    rows = [json.loads(s) for s in (out/'rows.jsonl').read_text().splitlines()]
    values = [r['fields'][0] for r in rows]
    null_offset = rows[0]['offset'] + 1
    assert raw[null_offset:null_offset+8] == b'00000000'
    assert values == [{'status':'blank'}, {'status':'valid', 'value':'1991-06-14'}]
    assert result['issues'] == {}
    assert raw == (out/'source.dbf').read_bytes()
    print(json.dumps({'gdal': gdal.VersionInfo('RELEASE_NAME'), 'gdal_reopened': oracle,
                      'null_date_bytes': '00000000', 'null_date_offset': null_offset,
                      'fieldbook': values, 'physical_rows': result['rows'],
                      'issues': result['issues']}, indent=2))
