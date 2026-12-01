"""Run documented end-to-end, exhaustive and negative checks from any directory."""
from copy import deepcopy
from functools import lru_cache
from itertools import product
import json
from pathlib import Path
import subprocess
import sys

from audit import audit
from kit import solve

ROOT = Path(__file__).resolve().parent


def invoke(*args, stdin=None):
    return subprocess.run([sys.executable, *args], cwd=ROOT, input=stdin, capture_output=True, text=True)


def oracle(data):
    # Enumerate an individual physical SKU choice per slot; memoize exhausted states.
    stock = tuple(row['available'] for row in data['stock'])
    sku = [row['sku'] for row in data['stock']]
    slots = [tuple(i for i,s in enumerate(sku) if s in row['approved'])
             for row in data['requirements'] for _ in range(row['per_kit'])]
    @lru_cache(None)
    def longest(state, pos):
        scores = [0]
        for i in slots[pos]:
            if state[i]:
                after = list(state)
                after[i] -= 1
                scores.append(1 + longest(tuple(after), (pos+1)%len(slots)))
        return max(scores)
    return longest(stock, 0)//len(slots)


def main():
    probe = invoke('evidence/v0.py')
    assert probe.returncode == 0 and probe.stdout == (ROOT/'evidence/v0.txt').read_text()
    example = json.loads((ROOT/'examples/workbench.json').read_text())
    cli = invoke('kit.py', 'examples/workbench.json')
    assert cli.returncode == 0 and cli.stdout == (ROOT/'evidence/workbench.json').read_text()
    result = json.loads(cli.stdout)
    assert result['complete_kits'] == 2
    assert invoke('audit.py', 'examples/workbench.json', 'evidence/workbench.json').returncode == 0
    for key in ('stock', 'requirements'):
        example[key].reverse()
    for row in example['requirements']:
        row['approved'].reverse()
    assert solve(example) == result
    print('Demo: 2 complete kits, 5 bin picks, 3-unit shortfall for 3 kits; order reversal invariant')
    cases = 0
    for choices in product([['A'], ['B'], ['A','B']], repeat=2):
        for qty in product(range(1,3), repeat=2):
            for stock in product(range(4), repeat=2):
                doc = dict(requirements=[dict(line=str(i), approved=s, per_kit=q)
                                         for i,(s,q) in enumerate(zip(choices,qty))],
                           stock=[dict(bin='R', sku=s, available=n) for s,n in zip('AB',stock)])
                r = solve(doc)
                audit(doc,r)
                assert r['complete_kits'] == oracle(doc), doc
                cases += 1
    print(f'{cases} exhaustive snapshots match independent unit-assignment oracle and certificate audit')
    for n in (0, 10**20):
        doc = dict(requirements=[dict(line='source', per_kit=3, approved=['source'])],
                   stock=[] if not n else [dict(bin='source', sku='source', available=n)])
        r = solve(doc)
        assert r['complete_kits'] == n//3
        audit(doc,r)
    invalid = ['{}','{','{"requirements":[],"stock":[]}', '{"stock":[],"stock":[]}',
               json.dumps(dict(requirements=[dict(line='A',approved=['B'],per_kit=True)],stock=[]))]
    for raw in invalid:
        p = invoke('kit.py','-', stdin=raw)
        assert p.returncode == 2 and 'Traceback' not in p.stderr and not p.stdout
    assert invoke('kit.py','examples/invalid.json').returncode == 2
    for field in ('deficit','available','min_cut_capacity','required'):
        r = deepcopy(result)
        r['next_kit_shortage'][field] += 1
        try:
            audit(example, r)
        except ValueError:
            pass
        else:
            raise AssertionError(field)
    print('Zero/huge stock, colliding node labels, 6 invalid inputs and 4 corrupted certificates checked')


if __name__ == '__main__':
    main()
