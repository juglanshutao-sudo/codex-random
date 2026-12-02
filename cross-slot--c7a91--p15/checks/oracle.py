"""Brute-force every binary 3×3 board and every subset of its eight words."""
from collections import Counter
from itertools import product
from pathlib import Path
import json
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit import audit, prepare

words = [''.join(bits) for bits in product('AB', repeat=3)]
complete = []
for letters in product('AB', repeat=9):
    rows = [''.join(letters[n:n+3]) for n in (0,3,6)]
    cols = [''.join(col) for col in zip(*rows)]
    if len(set(rows+cols)) == 6:
        complete.append((rows, set(rows+cols)))
counts = Counter()
false_clear = None
for mask in range(256):
    lex = {w for i,w in enumerate(words) if mask & (1<<i)}
    result = audit(prepare({'grid':['...']*3, 'words':sorted(lex)}), budget=1000)
    oracle = [rows for rows, needed in complete if needed <= lex]
    exact = result['exact']
    assert exact['status'] == ('completed' if oracle else 'inconsistent'), (lex,result)
    if oracle:
        assert exact['solution']['grid'] in oracle and result['local_status'] == 'checks-pass'
        for rows in oracle:
            for s,data in result['slots'].items():
                filled = ''.join(rows[r-1][c-1] for r,c in data['cells'])
                assert filled in data['domain'], (lex, s, filled)
    elif result['local_status'] == 'checks-pass' and false_clear is None:
        false_clear = dict(grid=['...']*3, words=sorted(lex), exact=exact, matching=result['matching'])
    counts[(result['local_status'], exact['status'])] += 1
print(json.dumps(dict(binary_boards=512, lexicon_subsets=256,
                      distinct_valid_boards=len(complete),
                      outcomes={'/'.join(k):v for k,v in counts.items()},
                      first_passing_but_inconsistent=false_clear),indent=2))
