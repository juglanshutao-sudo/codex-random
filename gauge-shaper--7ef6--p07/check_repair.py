"""Enumerate all larger row counts up to each proposed extension and reconstruct contour errors."""
import json
from pathlib import Path
from fractions import Fraction
from itertools import product
from shaper import plan

base = json.loads(Path("examples/sleeve.json").read_text())
repairs = 0
for legal, first, last, n, end in product(["all","odd","even"], range(4), range(3), range(3,8), [4,8,12]):
    spec = base | dict(first_plain=first,last_plain=last,legal=legal,height=n,end_width=end,
                       start_width=2,swatch_rows=10,swatch_stitches=10,repeat=2,border=0,tolerance=0)
    out = plan(spec)
    if out["status"] != "ready":
        r = out["repair"]
        for size in range(n,r["suggested_rows"]+1):
            slots = [i for i in range(1,size+1) if i>first and size-i>=last
                     and (legal=="all" or (i%2==1)==(legal=="odd"))]
            if size==n:
                assert r["extra_eligible_rows"]==(end-2)//2-len(slots)
            assert (2+len(slots)*2>=end)==(size==r["suggested_rows"])
        out=plan(spec | {"height":r["suggested_height"]})
        assert out["status"]=="ready" and out["finish"]==end
        repairs+=1
    live=[out["cast_on"]]+[row["stitches"] for row in out["worksheet"]]
    errors=[abs(x-2-Fraction(i*(end-2),len(live)-1)) for i,x in enumerate(live)]
    assert Fraction(out["max_contour_error"])==max(errors) and out["max_error_row"]==errors.index(max(errors))
print(f"{repairs} minimal extensions validated by enumeration; 540 contour profiles checked")
