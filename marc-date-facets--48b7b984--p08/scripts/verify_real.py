"""Compare a fresh end-to-end CLI run with an independent PyMARC extraction."""
import csv
import hashlib
import importlib.metadata
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from pymarc import parse_xml_to_array

root = Path(__file__).resolve().parents[1]
source = Path(sys.argv[1])
print('pymarc', importlib.metadata.version('pymarc'), flush=True)
assert hashlib.sha256(source.read_bytes()).hexdigest() == json.loads((root/'examples/upstream.json').read_text())['sha256']
reference = parse_xml_to_array(str(source), strict=True)
with tempfile.TemporaryDirectory() as temp:
    for year, expected in [(1957, ['hit', 'miss']), (1994, ['miss', 'hit']), (2020, ['miss', 'possible'])]:
        dest = Path(temp) / str(year)
        subprocess.run([sys.executable, str(root/'facets.py'), str(source), '--start',str(year),
                        '--end',str(year), '--unknown','exclude','--out',str(dest)], check=True)
        with (dest/'facets.csv').open(newline='') as stream:
            rows = list(csv.DictReader(stream))
        assert [r['verdict'] for r in rows] == expected
        for row, record in zip(rows, reference, strict=True):
            field = record['008'].data
            assert (row['id'],row['raw008'],row['type'],row['date1'],row['date2']) == (
                record['001'].data, field, field[6], field[7:11], field[11:15])
            print(year, row['id'], row['role'], row['verdict'], record['260']['c'], flush=True)
        assert rows[1]['end_state'] == 'open' and not rows[1]['end_max']
print('PASS — 2 upstream records x 3 windows, exact identifiers, fixed positions, and report semantics.')
