"""Feasibility probe: both rhombi and full clipped area before illustration."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from grid import make_patch, Singular

regular = (.13,.21,-.17,.08,-.25)
for phases,resolve in ((regular,False),((0.,)*5,False),((0.,)*5,True)):
    try:
        tiles,_,shift = make_patch(phases,0j,60,75,8,resolve)
    except Singular as err:
        print('Rejected singular input:', err)
        continue
    area = sum(t.visible for t in tiles)
    thick = sum(t.thick for t in tiles)
    print(f'{len(tiles)} tiles ({thick} thick), visible {area:.8f} / 4500 mm2; perturbation {shift:g}')
    assert 0 < thick < len(tiles) and abs(area-4500)<1e-6
