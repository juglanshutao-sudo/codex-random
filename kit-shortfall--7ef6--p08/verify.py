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
from review_regressions import run as hall_regressions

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


def brute_restock(doc, target):
    # Enumerate added A/B quantities from zero upward. The original assignment
    # oracle evaluates each augmented stock snapshot without invoking flow.
    trial = deepcopy(doc)
    for total in range(1 + sum(r['per_kit'] for r in doc['requirements'])):
        for a in range(total+1):
            for row, extra in zip(trial['stock'], (a, total-a)):
                row['available'] = next(base['available'] for base in doc['stock']
                                        if base['sku'] == row['sku']) + extra
            if oracle(trial) >= target:
                return total
    raise AssertionError('Adding one full set of parts must suffice')


def restock_regressions():
    xy = json.loads((ROOT/'examples/xy.json').read_text())
    cmd = invoke('kit.py', '--replenish', '-', stdin=json.dumps(xy))
    assert cmd.returncode == 0 and cmd.stdout == (ROOT/'evidence/xy-restock.json').read_text()
    check = invoke('audit.py','--require-replenishment','examples/xy.json','evidence/xy-restock.json')
    assert check.returncode == 0, check.stderr
    assert invoke('audit.py','--require-replenishment','examples/workbench.json','evidence/workbench.json').returncode == 2
    plan = json.loads(cmd.stdout)
    assert plan['replenishment']['add_by_sku'] == {'X':1,'Y':1}
    for change in ('wrong mix','collision','duplicate pick','dropped pick'):
        damaged = deepcopy(plan)
        r = damaged['replenishment']
        if change == 'wrong mix':
            r['add_by_sku'] = {'X':2}
        elif change == 'collision':
            r['receiving_bin'] = 'Bin'
        elif change == 'duplicate pick':
            r['next_pick_list'].append(r['next_pick_list'][0])
        else:
            r['next_pick_list'].pop()
        try:
            audit(xy, damaged, True)
        except ValueError:
            pass
        else:
            raise AssertionError(change)
    xy['stock'][0]['bin'] = 'Proposed receipts'
    xy['stock'][1]['bin'] = 'Proposed receipts+'
    plan = solve(xy, True)
    assert plan['replenishment']['receiving_bin'] == 'Proposed receipts++'
    audit(xy,plan,True)
    print('V3: X/Y mix 1+1 certified; wrong mix, bin alias, overpick, missing pick and stripped plan rejected')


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
                r = solve(doc, True)
                audit(doc, r, True)
                assert r['replenishment']['minimum_added_units'] == brute_restock(doc, r['complete_kits']+1)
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
    print('V3: all 576 restock minima match independent enumeration of added units and assignments')
    restock_regressions()
    hall_regressions()
    print('Zero/huge stock, colliding node labels, 6 invalid inputs and 4 corrupted certificates checked')


if __name__ == '__main__':
    main()
