"""Reproduce the independent field-precedence issue through public list/report commands."""
import csv
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from verify import cli, rows

fields = dict(MY_GRIDSQUARE='FN31PR',CALL='DEMO2',QSO_DATE='20260210',TIME_ON='1100',
              MODE='CW',BAND='2m',QSL_RCVD='Y',GRIDSQUARE='FN42')
cases = [
    {'APP_LOTW_OWNCALL':'demo1/am'},
    {'STATION_CALLSIGN':'DEMO1/AM'},
    {'STATION_CALLSIGN':'demo1/am','APP_LOTW_OWNCALL':'DEMO1/AM'},
    {'APP_LOTW_OWNCALL':'DEMO1/MM'},
    {'STATION_CALLSIGN':'DEMO1/MM','APP_LOTW_OWNCALL':'DEMO1/AM'},
    {'STATION_CALLSIGN':'DEMO1/AM','APP_LOTW_OWNCALL':'DEMO1/MM'},
    {'STATION_CALLSIGN':'DEMO1','CALL':'DEMO2/AM'},
    {'STATION_CALLSIGN':'DEMO1','APP_LOTW_OWNCALL':'demo1','QSL_RCVD':'N'}
]
with tempfile.TemporaryDirectory() as name:
    work = Path(name)
    data = '<PROGRAMID:4>LoTW<EOH>\n'
    for r in cases:
        data += ''.join(f'<{k}:{len(v)}>{v}' for k,v in (fields|r).items()) + '<EOR>\n'
    source = work/'stations.adi'
    source.write_text(data,encoding='ascii')
    cli('list',source,'--issues',work/'issues.csv')
    assert {r['record'] for r in rows(work/'issues.csv')} == {'5','6'}
    for out,call,proofs,air in [('air','DEMO1/AM',0,3),('ship','DEMO1/MM',1,0),('ground','DEMO1',0,1)]:
        dest = work/out
        cli('report',source,'--at',call+'@FN31PR','--band','2m','--out',dest)
        assert sum(bool(r['proof_source']) for r in rows(dest/'grids.csv')) == proofs
        assert sum('航空' in r['reason'] for r in rows(dest/'review.csv')) == air
    print('8 LoTW records across source precedence, case, conflict, air at either end, maritime and unconfirmed ground.')
    print('3 own /AM and 1 remote /AM excluded; 2 contradicting station pairs quarantined; /MM retains one grid.')
