"""Observe two baseline failures with the distributed historical excerpt."""
from pathlib import Path
import json

lines = Path('examples/vallado.tle').read_text().splitlines()
# Drop the first line 2: the next unrelated header lands in its place.
damaged = lines[:1] + lines[2:]
pairs = [(2*i+1, 2*i+2, a[0], b[0], a[2:7], b[2:7])
         for i, (a, b) in enumerate(zip(damaged[::2], damaged[1::2]))]
future = lines[0][:18] + '00181.10000000' + lines[0][32:]
def fix(line):
    return line[:68] + str(sum(int(c) if c.isdigit() else c == '-' for c in line[:68]) % 10)
future = fix(future)
archive = [*lines[:2], future, lines[1]]
print(json.dumps({
    'damaged_input_lines': damaged, 'blind_fixed_pairs': pairs,
    'archive_input_lines': archive, 'cutoff_utc': '2000-06-28T00:00:00Z',
    'last_in_file_epoch': archive[-2][18:32], 'expected_eligible_epoch': lines[0][18:32],
    'pairing_oracle': [[2,3],[4,5]], 'reject_oracle': [1]
}, indent=2))
