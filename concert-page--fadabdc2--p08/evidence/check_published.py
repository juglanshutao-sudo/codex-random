"""Recheck the two upstream editions after downloading the named originals."""
import csv
import hashlib
import io
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECKS = [
    ('ActorPreludeSample', '555d6d74718dcb4efb2faf7ef43a9691acdd7799be280f48b4ee9af1a85b8b2f', 1951,
     {'P1':('7','B5','B6'), 'P4':('11','Db4','Gb3'), 'P5':('7','C#6','B5'),
      'P6':('11','Ab3','Gb2'), 'P22':('4','F2','F1')}),
    ('MozartTrio', '8d491c8db4d19c886ec157e2c26fdda91ee8faa801e24b31aaf8cf092d73c63f', 186,
     {'P1':('0','C5','A4'), 'P2':('1','A4','A4')}),
]

if len(sys.argv) != 2:
    sys.exit('Usage: python3 evidence/check_published.py DIRECTORY_WITH_BOTH_MUSICXML_FILES')
for name, digest, n, first_pitched in CHECKS:
    file = Path(sys.argv[1]) / (name + '.musicxml')
    assert hashlib.sha256(file.read_bytes()).hexdigest() == digest, f'{name}: edition mismatch'
    output = subprocess.check_output([sys.executable, '-B', str(ROOT / 'concert_page.py'), file], text=True)
    notes = list(csv.DictReader(io.StringIO(output)))
    assert len(notes) == n
    for part, expected in first_pitched.items():
        first = next(row for row in notes if row['part'] == part)
        assert tuple(first[k] for k in ('measure','written','concert')) == expected
    print(f'{name}: {n} pitched events; {len(first_pitched)} independent first-note interval checks passed; sha256 {digest}')
