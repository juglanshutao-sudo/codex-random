"""V0 executable probe: prevent a damaged memo from absorbing the next site's text."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from make_example import build
from memo_bounds import extent, pointer

_, dbt = build()
cases = [extent(dbt, 1, 3, 2048), extent(dbt, 4, 5, 2048), extent(dbt, 99, None, 2048)]
assert cases[0]['end'] == 1023 and cases[0]['terminator_end'] == 1025
assert cases[1]['status'] == 'unterminated' and cases[1]['inspected_end'] == 2560
assert cases[2]['status'] == 'outside_file'
assert pointer(b'       one') == ('invalid_pointer', None)
print(json.dumps(cases, indent=2))
