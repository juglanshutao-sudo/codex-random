from hashlib import sha256
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from adif import grid_list, parse

raw = Path(sys.argv[1]).read_bytes()
assert sha256(raw).hexdigest() == '39c24578a4230c208ee53d78732cbf854a8b9378654d12ed1d8185d4da3a1e6c'
header, rows = parse(raw)
assert header['ADIF_VER'] == '3.1.6' and len(rows) == 6191
keys = [grid_list(r['VUCC_GRIDS']) for r in rows if 'VUCC_GRIDS' in r]
assert keys == [['EM97','EM98','FM07','FM08']]*2
assert '\r\n' in rows[0]['QSO_TRANSCRIPT']
assert parse(b'<comment:5><EOR><call:1>X<eor>')[1] == [{'COMMENT':'<EOR>', 'CALL':'X'}]
assert grid_list('RJ90,AJ00') == ['AJ00','RJ90']
for bad in ['FN31,FN42','FN31,FN31','FN31,FN32,FN33','FN31,FN32,FN33,FN34']:
    try:
        grid_list(bad)
    except ValueError:
        continue
    raise AssertionError(bad)
print('ADIF archive member SHA-256 verified; ADI 3.1.6 / 6191 records; two equivalent four-grid fields.')
print('CRLF transcript, embedded <EOR>, dateline pair accepted; diagonal, duplicate, 3-grid, 4-in-line rejected.')
