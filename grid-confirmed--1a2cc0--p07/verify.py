"""Regression checks through the CLI and direct checks of scientific boundaries."""
import csv
from itertools import permutations
from pathlib import Path
import subprocess
import sys
import tempfile

from adif import grid_list, parse
from worksheet import contact


def cli(*args, code=0):
    cmd = [sys.executable, '-B', 'run.py', *map(str,args)]
    r = subprocess.run(cmd,capture_output=True,text=True)
    assert r.returncode == code, (cmd,r.stdout,r.stderr)
    return r


def rows(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))


def rejected(fn, value):
    try:
        fn(value)
    except ValueError:
        return
    raise AssertionError(value)


def main():
    fixture = Path('examples/field-day.adi')
    lotw = Path('examples/lotw-format.adi')
    scope = ('--at','DEMO0@FN31PR','--band','2m')
    assert '3 个' in cli('list',fixture).stdout
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        cli('list',fixture,'--issues',work/'missing.csv')
        assert [r['record'] for r in rows(work/'missing.csv')] == ['10']
        base, checked, official = (work/x for x in ('base','checked','lotw'))
        cli('report',fixture,*scope,'--out',base)
        result = cli('report',fixture,*scope,'--out',checked,'--cards','examples/cards-checked.csv')
        assert '3 个有逐格证据' in result.stdout
        assert all(not r['proof_source'] for r in rows(base/'grids.csv'))
        table = {r['grid']:r for r in rows(checked/'grids.csv')}
        assert sorted(table) == ['EM97','EM98','FM07','FM08','FN41','FN42','FN43']
        assert {g for g,r in table.items() if r['proof_source']} == {'EM97','FM07','FN42'}
        assert (table['FN42']['first_qso'],table['FN42']['proof_qso']) == ('1','2')
        assert {r['record'] for r in rows(checked/'review.csv')} == {'7','8','9','10','12'}
        assert len(rows(checked/'evidence.csv')) == 9
        cli('report',lotw,*scope,'--out',official)
        assert {r['grid'] for r in rows(official/'grids.csv')} == {'AJ00','RJ90','FN43'}
        assert {r['proof_source'] for r in rows(official/'grids.csv')} == {'LoTW report'}
        cli('report',fixture,*scope,'--out',base,code=2)
        alter = work/'edited.adi'
        alter.write_bytes(fixture.read_bytes()+b'\n')
        cli('report',alter,*scope,'--cards','examples/cards-checked.csv','--out',work/'bad',code=2)
        assert not (work/'bad').exists()
        for filename, new_at, band, expected in [('second','DEMO0@FN31RA','2m','FN45'),('six','DEMO0@FN31PR','6m','FN44')]:
            folder = work/filename
            cli('report',fixture,'--at',new_at,'--band',band,'--out',folder)
            assert [r['grid'] for r in rows(folder/'grids.csv')] == [expected]
    base = parse(fixture.read_bytes())[1][0]
    for changes in ({'QSO_DATE':'20260229'}, {'QSO_DATE':'19821231'}, {'TIME_ON':'2400'},
                    {'PROP_MODE':'RPT'},{'QSO_COMPLETE':'NIL'},{'FREQ':'432.1'},{'FREQ_RX':'432.1'},
                    {'CALL':'DEMO3/AM'},{'MODE':''},{'SWL':'Y'},{'GRIDSQUARE':'FN42zz'}):
        rejected(contact, base|changes)
    assert contact(base|{'FREQ':'144.1','BAND':''})['band']=='2m'
    for seq in permutations(('RJ99','AJ09','RK90','AK00')):
        assert len(grid_list(','.join(seq)))==4
    for invalid in ('AA00,AR09','AA00,BB11','AA00,AA00','AA00,AA10,AA20,AA30'):
        rejected(grid_list,invalid)
    assert len(parse(lotw.read_bytes().replace(b'<APP_LoTW_EOF>',b'<APP_LoTW_EOF:1>1'))[1])==3
    for bad in (b'<CALL:3>X', b'<CALL:1>X', b'<CALL:1>X<CALL:1>Y<EOR>', b'<eoh><eoh>',
                b'<PROGRAMID:4>LoTW<APP_LOTW_NUMREC:1>2<EOH><CALL:1>X<EOR>'):
        rejected(parse,bad)
    print('CLI: three station/band profiles; 7 worked, 3 with per-grid evidence; 2-site and 2-band separation checked.')
    print('Paper re-import: first contact retained; four-grid claim reduced to two checked grids; changed input rejected.')
    print('LoTW-format report: three supported grids, one record with missing geography; typed/lengthless end markers supported.')
    print('Boundaries: 24 dateline corner permutations; invalid geometry, ADI damage, 11 QSO exclusions, frequency inference checked.')


if __name__=='__main__':
    main()
