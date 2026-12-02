"""Compare all rows of QGIS' packaged processing table with independent GDAL."""
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

APP = Path(__file__).resolve().parents[1] / 'fieldbook.py'
SOURCE = Path('/usr/share/qgis/python/plugins/processing/tests/testdata/table.dbf')
with TemporaryDirectory() as tmp:
    dest = Path(tmp)/'export'
    status = subprocess.check_output([sys.executable, APP, 'export', SOURCE, dest], text=True)
    rows = [json.loads(s) for s in (dest/'rows.jsonl').read_text().splitlines()]
    manifest = json.loads((dest/'manifest.json').read_text())
    layer = json.loads(subprocess.check_output(['ogrinfo', '-json', '-features', SOURCE]),
                       parse_float=Decimal)['layers'][0]
    assert [f['name'] for f in layer['fields']] == [f['name'] for f in manifest['table']['fields']]
    assert len(rows) == len(layer['features']) == layer['featureCount']
    for row, feature in zip(rows, layer['features']):
        values = row['fields']
        assert [int(values[0]['decimal_text']), Decimal(values[1]['decimal_text']), values[2]['text']] == [
            feature['properties'][k] for k in ('ID', 'NUM_A', 'ST_A')]
    print(json.dumps({'qgis_fixture': SOURCE.name, 'input_sha256': hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
                      'reader': subprocess.check_output(['ogrinfo', '--version'], text=True).strip(),
                      'all_cells_equal': len(rows) * len(layer['fields']), 'export': json.loads(status)}, indent=2))
