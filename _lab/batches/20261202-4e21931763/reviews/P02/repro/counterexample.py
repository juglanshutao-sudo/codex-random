"""Search three-cell decoder tables for a minimal policy separation. Run from the frozen project."""
import itertools
import json
import subprocess
import sys
import tempfile
from fractions import Fraction
from functools import lru_cache
from pathlib import Path

def uniform_lifetime(table, policy):
    @lru_cache(None)
    def after(state):
        possible = set(table) - {table[state]}
        rewards = []
        for symbol in possible:
            children = [i for i, label in enumerate(table)
                        if label == symbol and (i | state) == i]
            reward = 0
            if children:
                selected = (min(children, key=lambda i: ((i ^ state).bit_count(), i))
                            if policy == 'minflip' else max(children, key=after))
                reward = 1 + after(selected)
            rewards.append(reward)
        return sum(rewards, Fraction(0)) / len(rewards)
    return after(0)

for tail in itertools.product(range(3), repeat=7):
    table = (0,) + tail
    if len(set(table)) < 3:
        continue
    fixed, optimal = [uniform_lifetime(table, p) for p in ('minflip','expect')]
    if optimal > fixed:
        break
else:
    raise AssertionError("missing witness")
with tempfile.TemporaryDirectory() as tmp:
    book = Path(tmp) / 'witness.json'
    book.write_text(json.dumps({'name':'three-cell witness','cells':3,'symbols':3,'decode':table}))
    rows = json.loads(subprocess.check_output([sys.executable,'wom.py','compare',str(book)]))
    values = {r['policy']: Fraction(r['mean_changes']) for r in rows}
    assert (values['minflip'], values['expect']) == (fixed, optimal)
print('decoder', table)
print('minflip', fixed, 'expect', optimal, 'delta', optimal - fixed)
print('wom.py compare matched the independent exact-fraction solver')
