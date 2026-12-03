import json
from walker import walk
from pathlib import Path
base = json.loads((Path(__file__).resolve().parents[1] / 'examples/horizontal.json').read_text())
cases = [
    ('torus', dict(h=[1],v=[1], dx=2,dy=1), '1', 'return'),
    ('long', {}, '2', 'return'),
    ('short', dict(sheet=3), '1', 'return'),
    ('reverse', dict(h=[2,3,1],v=[1,2,3],dx=-1), '3', 'return'),
    ('corner', dict(y='1/2',dy=1), '1/2', 'vertex'),
    ('double speed', dict(dx=2), '1', 'return'),
]
rows = []
for name, delta, t, kind in cases:
    data = {**base, **delta}
    events = walk(data)
    assert (events[-1][0],events[-1][2]) == (t,kind)
    rows.append(dict(case=name,input=data,events=events))
print(json.dumps(rows, ensure_ascii=False, indent=2))
