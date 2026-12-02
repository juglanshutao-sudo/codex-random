"""Executable first experiment: track columns even when two series share codes."""
from pathlib import Path

root = Path(__file__).resolve().parents[1]
for name in ('chattooga', 'pairing'):
    with (root / 'examples' / f'{name}.rdb').open() as source:
        table = [line.rstrip('\r\n').split('\t') for line in source if line[0] != '#']
    header, _, *records = table
    columns = [c for c in header if c[:1].isdigit() and not c.endswith('_cd')]
    print(name, len(records), 'records', len(columns), 'series')
    for col in columns:
        unique = sorted({row[header.index(col + '_cd')] for row in records}) if col + '_cd' in header else None
        print(f'  {col} qualifier values = {unique!r}')
    if name == 'pairing':
        for col, expected in zip(columns[:2], ['A,e','P']):
            assert records[0][header.index(col + '_cd')] == expected
    else:
        assert records[-1][header.index(columns[0] + '_cd')] == 'P'
