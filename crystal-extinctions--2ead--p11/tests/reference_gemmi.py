"""Optional independent crosscheck. Install gemmi and run python tests/reference_gemmi.py."""
from itertools import product
import json
from pathlib import Path
import sys
import gemmi

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
from model import parse_cell, reflection

audit = {}
for name,symbol in [("P","P m -3 m"),("I","I m -3 m"),("F","F m -3 m")]:
    operations = gemmi.SpaceGroup(symbol).operations()
    cell = parse_cell({"centering":name,"atoms":[{"xyz":[0,0,0],"weight":"1"}]})
    n = absent = 0
    for hkl in product(range(-4,5), repeat=3):
        flagged = operations.is_systematically_absent(hkl)
        exact = reflection(cell,hkl)["C"]==["0","0"]
        if flagged != exact: raise AssertionError((symbol,hkl,flagged,exact))
        n += 1
        absent += int(flagged)
    audit[name] = {"spacegroup":symbol,"hkl_count":n,"absent":absent,"mismatches":0}
print(json.dumps({"gemmi":gemmi.__version__,"range_per_axis":[-4,4],"groups":audit},indent=2))
