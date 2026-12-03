#!/bin/sh
set -eu
export LC_ALL=C
cd "$(dirname "$0")"
test "$(bison --version | head -n 1)" = "bison (GNU Bison) 3.8.2"
for mode in canonical-lr lalr; do
    bison -Dlr.type="$mode" --report=all --report-file="$mode.output" -o /dev/null classic.y 2>"$mode.stderr"
done
python3 - <<'PY'
import re
from pathlib import Path
def completed(mode):
    blocks = re.split(r'^State (\d+)\n', Path(mode+'.output').read_text(), flags=re.M)
    out = []
    for i in range(1, len(blocks), 2):
        body = blocks[i+1]
        rows = re.findall(r'^\s+\d+ ([AB]): c [.•]\s+\[([^\]]+)\]', body, re.M)
        if len(rows) == 2:
            out.append((blocks[i], rows))
    return out
before, after = completed('canonical-lr'), completed('lalr')
assert len(before) == 2 and {tuple(x[1] for x in rows) for _, rows in before} == {('d','e'),('e','d')}
assert len(after) == 1 and all(look == 'd, e' for _, look in after[0][1])
assert 'conflicts:' not in Path('canonical-lr.output').read_text()
assert 'conflicts: 2 reduce/reduce' in Path('lalr.output').read_text()
for mode, states in [('canonical-lr', before), ('lalr', after)]:
    for state, rows in states:
        print(mode, state, rows)
PY
