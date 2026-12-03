"""Independent two-onset probe, using explicit hand-tabulated observations."""
fixtures = [
    ('钥', [('pum','tum','pum','pum'),('tum','tum','tum','tum')], ('tum','pum'), 'pum'),
    ('梭', [('kim','kim','kim','him'),('gim','kim','kim','gim')], ('kim','kim'), 'gim'),
    ('砣', [('sun','sun','sun','sun'),('zun','sun','sun','sun')], ('sun','sun'), 'sun'),
]
counts = []
for name, records, seen, seal in fixtures:
    feasible = [r for r in records if r[1:3] == seen]
    predictions = sorted({r[3] for r in feasible})
    baseline = next(r for r in records if r[1] == seen[0])
    print(name, 'roots', [r[0] for r in feasible], 'seal options', predictions,
          'north-only first', baseline[0], 'predicts', baseline[3], 'actual', seal)
    counts.append((len(feasible),len(predictions)))
assert counts == [(1,1),(2,2),(2,1)]
# Rows are predicted by kim and gim respectively, in three available slips.
witnesses = [('北埠配件', ('kan','kan')),('芦汊配件', ('kan','gan')),('北埠抄本', ('kim','kim'))]
for name, values in witnesses:
    print(name, values, 'distinguishes', len(set(values)) > 1)
assert sum(a != b for _,(a,b) in witnesses) == 1
