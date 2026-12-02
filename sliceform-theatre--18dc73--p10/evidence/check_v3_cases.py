"""Check the 96 public parameter combinations recorded on baseline dc7b5d3."""
from itertools import product
from pathlib import Path
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from geometry import PRESETS, build
from sheets import write_sheets

# Eight V3 outcomes per row, ordered by spacing 6, 9, 12, 16 mm and aspect .75, 1.2.
VALID = {
    ('ridge', 55): '00000000',
    ('ridge', 80): '00000100',
    ('ridge', 112): '00000111',
    ('ridge', 136): '00000011',
    ('fish', 55): '00000000',
    ('fish', 80): '00010000',
    ('fish', 112): '11111100',
    ('fish', 136): '00001111',
    ('pear', 55): '11111111',
    ('pear', 80): '11111111',
    ('pear', 112): '00001111',
    ('pear', 136): '11111111',
}

if __name__=='__main__':
    count = 0
    with tempfile.TemporaryDirectory() as tmp:
        for (shape, width), expectations in VALID.items():
            for (spacing,aspect), expected in zip(product((6,9,12,16),(.75,1.2)),expectations):
                settings = dict(width=width,spacing=spacing,aspect=aspect,thickness=.38,clearance=.16,relief=.08)
                try:
                    a,b,_ = build(shape,**settings)
                    write_sheets(a+b,Path(tmp),PRESETS[shape][3],settings)
                    valid = True
                except ValueError:
                    valid = False
                assert valid == (expected=='1'), (shape,settings,expected)
                count += valid
    print(f'V3 compatibility: 96 parameter sets; {count} accepted, {96-count} rejected; zero changed outcomes.')
