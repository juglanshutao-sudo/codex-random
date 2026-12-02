from copy import deepcopy
from routes import LEAVES, all_routes, validate

rows = all_routes()
validate(rows)
print('PASS: 18 unique starts and 18 returns; all optional third voices at the same object; all end at 24.')
bad = deepcopy(rows)
bad[0]['pages'][5], bad[1]['pages'][5] = bad[1]['pages'][5], bad[0]['pages'][5]
for label, data, leaves in [('swap two return destinations', bad, LEAVES),
                            ('misprint a physical folio', rows, (LEAVES[1], LEAVES[0], *LEAVES[2:]))]:
    try:
        validate(data, leaves)
    except AssertionError as e:
        print('REJECT:', label, '→', e)
    else:
        raise RuntimeError('Missed defect: ' + label)
# Shift all three return stamps for one object onto their own first letters.
bad = deepcopy(rows)
for row in bad:
    if row['object'] == rows[0]['object']:
        row['pages'][5] = row['pages'][3]
try:
    validate(bad)
except AssertionError as e:
    print('REJECT: self-return →', e)
else:
    raise RuntimeError('Missed self-return')
