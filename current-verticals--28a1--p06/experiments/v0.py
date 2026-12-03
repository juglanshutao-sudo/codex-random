"""V0 独立试验。输入仅限三个随附的手算夹具。"""
import csv
from fractions import Fraction as F
from pathlib import Path

root = Path(__file__).resolve().parents[1]
for case, expected in [('acceptance', 8), ('paired', 8), ('reverse', -4)]:
    with (root / 'examples' / (case + '.csv')).open() as stream:
        rows = list(csv.DictReader(stream))
    x = [F(r['station_m']) for r in rows]
    cuts = [x[0]] + [(a+b)/2 for a,b in zip(x,x[1:])] + [x[-1]]
    area = flow = F(0)
    widths = []
    for i, row in enumerate(rows):
        width = cuts[i+1] - cuts[i]
        widths.append(width)
        panel = width * F(row['depth_m'])
        speed = F(row['v06_m_s'] or 0)
        if row['v02_m_s']:
            speed = (F(row['v02_m_s']) + F(row['v08_m_s'])) / 2
        area += panel
        flow += panel * speed
    print(case, 'widths_m=', [str(w) for w in widths], 'area_m2=', area, 'flow_m3_s=', flow)
    assert widths == [1,3,4,2] and area == 10 and flow == expected
