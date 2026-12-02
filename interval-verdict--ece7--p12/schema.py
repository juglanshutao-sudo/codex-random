"""Shared input vocabulary and network schema."""
# Canonical order doubles as an inverse map by reversal.
NAMES = ('before', 'meets', 'overlaps', 'starts', 'during', 'finishes', 'equals',
         'finished_by', 'contains', 'started_by', 'overlapped_by', 'met_by', 'after')
ALL = frozenset(NAMES)


def validate(data):
    if not isinstance(data, dict) or set(data) != {'intervals', 'constraints'}:
        raise ValueError('expected an object with intervals and constraints')
    names, rows = data['intervals'], data['constraints']
    if not isinstance(names, list) or not all(isinstance(n, str) and n.strip() for n in names):
        raise ValueError('intervals must be a list of non-blank names')
    if len(names) != len(set(names)):
        raise ValueError('duplicate interval name')
    index = {name: i for i, name in enumerate(names)}
    if not isinstance(rows, list):
        raise ValueError('constraints must be a list')
    constraints, ids = [], set()
    for i, row in enumerate(rows):
        if not isinstance(row, dict) or set(row) != {'id', 'left', 'right', 'allow'}:
            raise ValueError(f'constraint {i}: expected id, left, right, allow')
        tag, left, right, allow = (row[k] for k in ('id','left','right','allow'))
        if not isinstance(tag, str) or not tag.strip() or tag in ids:
            raise ValueError(f'constraint {i}: invalid or duplicate id')
        if not all(isinstance(n, str) and n in index for n in (left, right)):
            raise ValueError(f'{tag}: undeclared interval')
        if not isinstance(allow, list) or not all(isinstance(r, str) and r in ALL for r in allow):
            raise ValueError(f'{tag}: allow must be a list of Allen relation names')
        ids.add(tag)
        constraints.append((tag, index[left], index[right], frozenset(allow)))
    return names, constraints
