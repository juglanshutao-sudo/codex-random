"""Invoke from project directory to check case-sensitive SI conversion and provenance."""
from pathlib import Path
from tempfile import TemporaryDirectory
from shutil import copyfile
import subprocess,sys,json,csv
from decimal import Decimal
with TemporaryDirectory() as td:
    p=Path(td)
    for f in ['up.las','down.las','plan.json']:copyfile(Path('examples/hand')/f,p/f)
    for name,unit in [('up.las','mPa'),('down.las','MPa')]:
        (p/name).write_text((p/name).read_text().replace('GR.GAPI','GR.'+unit))
    plan=p/'plan.json';config=json.loads(plan.read_text());config['channels'][0]['unit']='MPa';plan.write_text(json.dumps(config))
    subprocess.run([sys.executable,'-B','splice.py','merge',str(plan),str(p/'out')],check=True)
    with (p/'out/depth.csv').open() as f: rows=list(csv.DictReader(f))
    with (p/'out/sources.csv').open() as f: units={x['source_unit'] for x in csv.DictReader(f)}
    assert [Decimal(x['gamma']) for x in rows]==[Decimal('0.00000003'),Decimal('200'),Decimal('0.00000001')],rows
    assert units=={'mPa','MPa'},units
    print('three converted readings and both raw unit spellings verified')
