"""Independent small-graph oracle. Enumerate every matching, including alternatives."""
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from blocks import analyze
from research.v0 import maximum_matchings


def check(rows, cols, edges, data):
    result = analyze(data)
    for side in ('under', 'over'):
        components = result['singular_components'][side]
        surplus = result['hall_surplus_unknowns' if side == 'under' else 'hall_surplus_equations']
        assert sum(c['deficiency'] for c in components) == surplus
        for component in components:
            cr, cc = set(component['equations']), set(component['unknowns'])
            neighbours = {r for r,c in edges if c in cc} if side == 'under' else {c for r,c in edges if r in cr}
            assert neighbours == (cr if side == 'under' else cc)
            assert component['deficiency'] == abs(len(cr)-len(cc)) > 0
    maxima = maximum_matchings(rows, cols, edges)
    rank = len(maxima[0])
    assert result['structural_rank'] == rank
    assert frozenset(map(tuple, result['matching'])) in maxima
    cover = result['minimum_vertex_cover']
    cv_r, cv_c = set(cover['equations']), set(cover['unknowns'])
    assert len(cv_r) + len(cv_c) == rank and all(r in cv_r or c in cv_c for r,c in edges)
    orows = set.union(*(set(rows) - {r for r,_ in m} for m in maxima))
    ucols = set.union(*(set(cols) - {c for _,c in m} for m in maxima))
    ocols = {c for r,c in edges if r in orows}
    urows = {r for r,c in edges if c in ucols}
    wrows, wcols = set(rows) - orows - urows, set(cols) - ocols - ucols
    for key, rs, cs in [('over', orows, ocols), ('under', urows, ucols), ('well', wrows, wcols)]:
        assert set(result['regions'][key]['equations']) == rs
        assert set(result['regions'][key]['unknowns']) == cs

    # Union of matching edges restricted to well-determined nodes; join overlapping pairs.
    clusters = [{('r', r)} for r in wrows] + [{('c', c)} for c in wcols]
    for r, c in frozenset.union(*maxima):
        if r not in wrows:
            continue
        combined = {('r', r), ('c', c)}
        touched = [s for s in clusters if s & combined]
        for s in touched:
            combined.update(s)
            clusters.remove(s)
        clusters.append(combined)
    found = [set(('r', r) for r in b['equations']) | set(('c',c) for c in b['unknowns'])
             for b in result['blocks'] if b['id'].startswith('B')]
    assert set(map(frozenset, found)) == set(map(frozenset, clusters))
    br = {r:i for i,b in enumerate(result['blocks']) for r in b['equations']}
    bc = {c:i for i,b in enumerate(result['blocks']) for c in b['unknowns']}
    assert all(br[r] >= bc[c] for r,c in edges)
    assert sorted(result['row_order']) == sorted(rows) and sorted(result['column_order']) == sorted(cols)
    assert {(r,c) for d in result['dependencies'] for r,c in d['incidence']} == {(r,c) for r,c in edges if br[r]!=bc[c]}
    return len(maxima)


def run():
    patterns = matchings = 0
    for m,n in product(range(4),repeat=2):
        rows, cols = [str(i) for i in range(m)], [str(i) for i in range(n)]
        pairs = list(product(rows,cols))
        for mask in range(1 << len(pairs)):
            edges = {edge for i,edge in enumerate(pairs) if mask & (1 << i)}
            model = dict(equations=rows, unknowns=cols, incidence=list(map(list, edges)))
            matchings += check(rows, cols, edges, model)
            patterns += 1
    print(f"all {patterns} incidence patterns of dimensions 0..3 × 0..3; {matchings} maximum matchings")
    examples = []
    for filename in ('cooling-loop','coupled-loop'):
        data = json.loads(Path(f'examples/{filename}.json').read_text())
        report = analyze(data)
        check(data['equations'], data['unknowns'], set(map(tuple,data['incidence'])), data)
        assert analyze({k:list(reversed(v)) for k,v in data.items()}) == report
        examples.append(report)
    assert [len(x['blocks']) for x in examples] == [5,4]
    print("cooling loop: one feedback incidence merges 2 scalar blocks; both input reorderings identical")
    cases = ['{}', '[]', '{"equations":[],"unknowns":[],"incidence":[[1]]}',
             '{"equations":[],"unknowns":[],"incidence":[["q","x"]]}',
             '{"equations":["q","q"],"unknowns":[],"incidence":[]}',
             '{"equations":[],"equations":[],"unknowns":[],"incidence":[]}', '{']
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / 'bad.json'
        for case in cases:
            f.write_text(case)
            p = subprocess.run([sys.executable,'-B','run.py',str(f)],capture_output=True)
            assert p.returncode == 2 and '输入错误' in p.stderr.decode() and not p.stdout
    print(f"{len(cases)} invalid inputs rejected by the public CLI without partial reports")
    for path in ['examples/cooling-loop.json','examples/coupled-loop.json']:
        p = subprocess.run([sys.executable,'-B','run.py',path,'--json'],check=True,capture_output=True)
        assert json.loads(p.stdout) == analyze(json.loads(Path(path).read_text()))
    print("both machine-readable CLI reports passed")
if __name__ == '__main__':
    from check_regions import check as check_local_shortages
    check_local_shortages()
    run()
