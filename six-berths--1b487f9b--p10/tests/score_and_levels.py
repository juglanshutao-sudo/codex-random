"""Verify shipped PDF cells and measured bar 11 contrasts against the action list."""
import csv
import json
from pathlib import Path

import fitz

root=Path(__file__).resolve().parents[1]
doc=fitz.open(root/'album/score.pdf')
assert len(doc)==3
with (root/'album/events.csv').open() as fp:
    events={(int(e['tick']),e['hand']):e for e in csv.DictReader(fp)}
held={}
count=0
for m,page in enumerate(doc):
    words=page.get_text('words')
    rows=sorted([w for w in words if w[4] in ('左手','右手')],key=lambda w:w[1])
    assert len(rows)==12
    for j,row in enumerate(rows):
        hand='LR'[j%2]
        assert row[4]==('左手' if hand=='L' else '右手')
        cells=sorted([w for w in words if abs(w[1]-row[1])<2 and w[0]>100],key=lambda w:w[0])
        assert len(cells)==8
        for k,cell in enumerate(cells):
            at=48*m+8*(j//2)+k
            e=events.get((at,hand))
            if e:
                tongue=e['tongue']
                if e['action']=='press':
                    held[hand]=tongue
                    expected='压'+tongue
                elif e['action']=='lift':
                    assert held.pop(hand)==tongue
                    expected='释'+tongue
                else:
                    expected={.46:'轻',.73:'敲',.96:'重'}[float(e['velocity'])]+tongue
            else:
                expected='持'+held[hand] if hand in held else '·'
            assert cell[4]==expected,(m,j,k,cell[4],expected)
            count+=1
assert not held
print(f'{len(doc)} A4 pages / {count} printed cells / {len(events)} events match')
levels=json.loads((root/'album/levels.js').read_text().split('=',1)[1].rstrip(';\n'))
def difference(t):
    i=round((t-levels['start'])/levels['step'])
    return [round(a[i]-b[i],1) for a,b in zip(levels['curves']['six-berths'],levels['curves']['open-tongues'])]
for t in (32.6,33.1,33.6):
    print(t,'target D3 / D5 difference (dB)',difference(t))
assert max(map(abs,difference(32.6)))<.5
assert difference(33.1)[0]<-30 and abs(difference(33.1)[1])<.5
assert difference(33.6)[1]<-40
