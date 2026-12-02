"""Probe a simultaneous bases-loaded walk in the original game record."""
import csv
from pathlib import Path

path = Path(__file__).resolve().parents[1] / 'examples' / 'DET198404100.EVA'
with path.open(newline='', encoding='latin-1') as stream:
    rows = list(csv.reader(stream))
# Expected identities immediately before line 65, read from lines 61,62,64.
start = {'1': rows[63][3], '2': rows[61][3], '3': rows[60][3]}
row = rows[64]
assert row[6].startswith('W.')
runners = dict(start, B=row[3])
moves = [('B', '1')] + [tuple(x.split('-')) for x in row[6].split('.')[1].split(';')]
result = {to: runners[fr] for fr, to in moves}
assert result == {'1':'johnh001','2':'lemoc001','3':'hernl001','H':'gibsk001'}
print(f'game={rows[0][1]} source_line=65 event={row[6]}')
print('start=', start, 'batter=', row[3])
print('destinations=', result)
print('runs credited on this play=1')
