"""Exercise two-file attribution through the public CLI; compare kept output to release evidence."""
from hashlib import sha256
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from verify import cli, rows
from adif import parse

local = Path('examples/field-day.adi')
external = Path('examples/field-day-lotw.adi')
cards = Path('examples/cards-checked.csv')
scope = ['--at','DEMO0@FN31PR','--band','2m']


def emit(path, program, records):
    body = f'<PROGRAMID:{len(program)}>{program}<EOH>\n'
    for r in records:
        body += ''.join(f'<{k}:{len(v)}>{v}' for k,v in r.items()) + '<EOR>\n'
    path.write_bytes(body.encode('ascii'))


with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    folder = work/'full'
    cli('report',local,*scope,'--cards',cards,'--lotw',external,'--out',folder)
    grid = {r['grid']:r for r in rows(folder/'grids.csv')}
    assert len(grid) == 7 and sum(bool(r['proof_source']) for r in grid.values()) == 6
    assert grid['FN42']['proof_source'] == 'paper checked + LoTW report'
    assert grid['FN42']['first_qso'] == '1' and grid['FN42']['proof_qso'] == '2'
    assert grid['FN42']['proof_report_qso'] == '3'
    audit = {r['call']:r for r in rows(folder/'reconciliation.csv')}
    assert audit['DEMO3']['supported_grids'] == 'EM98 FM08'
    assert audit['DEMO1']['supported_grids'] == '' and audit['DEMO1']['report_grids'] == 'FN31'
    assert audit['DEMO13']['lotw_records'] == '5 6' and not grid['FN41']['proof_source']
    assert audit['DEMO99']['result'] == '仅在 LoTW 报告中出现' and 'FN53' not in grid
    assert audit['']['lotw_records'] == '8' and '冲突' in audit['']['result']
    assert '未确认' in audit['DEMO11']['result']
    for f in (local,external):
        assert sha256(f.read_bytes()).hexdigest() in (folder/'summary.txt').read_text()
    for f in folder.iterdir():
        assert f.read_bytes() == (Path('evidence/reconciled')/f.name).read_bytes()
    cli('report',local,*scope,'--lotw',local,'--out',work/'bad',code=2)
    assert not (work/'bad').exists()
    row = parse(local.read_bytes())[1][0]
    foreign = row | {'QSL_RCVD':'Y'}
    for i,(left,right) in enumerate([
        ([row,row],[foreign]), ([row],[foreign|{'TIME_ON':'130101'}]),
        ([row],[foreign|{'SUBMODE':'USB'}]), ([row],[foreign|{'MY_GRIDSQUARE':'FN31'}]),
        ([row],[foreign|{'PROP_MODE':'SAT'}]), ([row],[foreign|{'BAND_RX':'70cm'}]),
        ([row],[foreign|{'STATION_CALLSIGN':'OTHER'}]), ([row],[foreign|{'BAND':'6m'}]),
        ([row],[foreign|{'QSL_RCVD':'N'}]), ([row],[foreign|{'GRIDSQUARE':''}]),
        ([row],[foreign|{'APP_LOTW_OWNCALL':'DEMO0/AM'}])
    ]):
        a,b,d = work/f'a{i}', work/f'b{i}', work/f'd{i}'
        emit(a,'Example',left)
        emit(b,'LoTW',right)
        cli('report',a,*scope,'--lotw',b,'--out',d)
        assert all(not r['proof_source'] for r in rows(d/'grids.csv')), i
print('Two-file CLI: 7 worked, 6 supported (3 with checked cards alone); source-record references and both hashes verified.')
print('Local #3 four grids vs. report #2 two grids: EM98 and FM08 added; FN42 kept its independent paper + LoTW evidence.')
print('Wrong location, partial overlap, duplicated report key, report-only, unconfirmed and conflicting identity traced in audit.')
print('11 negative cross-file cases received zero credit; all six archived report outputs reproduced byte-for-byte.')
