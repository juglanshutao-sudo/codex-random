"""Check the two independent bottom-side conventions on real KiCad exports."""
import csv
import math
from pathlib import Path

base = Path(__file__).resolve().parent
for filename, pre_negated in [('mm.csv', False), ('mm-negated.csv', True)]:
    with (base / filename).open() as source:
        for row in csv.DictReader(source):
            bottom = row['Side'] == 'bottom'
            x = float(row['PosX']) * (-1 if bottom and pre_negated else 1)
            y = float(row['PosY'])
            rad = math.radians(float(row['Rot']))
            local = math.degrees(math.atan2(math.sin(rad) * (-1 if bottom else 1), math.cos(rad))) % 360
            expected = {'R1': (3, 5, 10), 'R2': (7, 5, 350), 'D3': (6, 11, 322.5)}[row['Ref']]
            assert all(math.isclose(a, b) for a, b in zip((x, y, local), expected))
            print(filename, row['Ref'], x, y, local)
