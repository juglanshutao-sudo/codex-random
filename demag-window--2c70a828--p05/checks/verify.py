"""Run analytic and independent-data checks without installing a test runner."""
import json
from pathlib import Path
import sys

import numpy as np

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
import demag


def sample(vectors):
    return [dict(row=i+2,step=i,vector=v,quality="good",reason="",method="TH_C")
            for i,v in enumerate(vectors)]


def rejected(action, phrase):
    try:
        action()
    except ValueError as err:
        assert phrase in str(err),str(err)
    else:
        raise AssertionError(f"expected {phrase}")


base=np.array([3.,4.,-5.])
rows=sample([t*base for t in [5,4,3,2,1]])
pure=demag.analyze(rows,0,4,{})["fit"]
assert np.allclose([pure["dec_deg"],pure["inc_deg"],pure["mad_deg"],pure["dang_deg"]],
                   [53.130102354,-45,0,0],atol=1e-6)
print("analytic line D, I, MAD, DANG:",*[round(pure[k],8) for k in ("dec_deg","inc_deg","mad_deg","dang_deg")])
shifted=sample([t*base+[4,-3,0] for t in [5,4,3,2,1]])
offset=demag.analyze(shifted,0,4,{})["fit"]
assert abs(offset["dang_deg"]-np.degrees(np.arctan2(5,3*np.linalg.norm(base))))<1e-8
print("translated straight line DANG:",round(offset["dang_deg"],8))
for scale in [1e-100,1e100]:
    f=demag.analyze(sample([scale*r["vector"] for r in rows]),0,4,{})["fit"]
    assert np.allclose(f["axis"],pure["axis"])
mixed=sample([t*base for t in [5,4,3,2,1]])
mixed[2]["vector"]=[1,100,50]
masked=demag.analyze(mixed,0,4,{4:"logged transient"})
assert np.allclose(masked["fit"]["axis"],pure["axis"])
assert masked["measurements"][2]["exclusion_reasons"]==["logged transient"]
print("excluded row 4 retained in ledger; axis recovered")
zero_center=sample([t*base for t in [2,1,0,-1,-2]])
assert demag.analyze(zero_center,0,4,{})["fit"]["dang_deg"] is None
pole=demag.analyze(sample([[0,0,t] for t in [3,2,1]]),0,2,{})["fit"]
assert pole["dec_deg"] is None and pole["inc_deg"]==90.
rejected(lambda: demag.analyze(sample([[1,1,1]]*4),0,3,{}),"coincide")
rejected(lambda: demag.analyze(sample([[1,0,0],[0,1,0],[-1,0,0],[0,-1,0]]),0,3,{}),"tied")
rejected(lambda: demag.analyze(sample([[1,0,0],[4,0,0],[1,0,0]]),0,2,{}),"polarity")
rejected(lambda: demag.analyze(rows,1,2,{}),"three distinct")
print("undefined center, vertical declination, tie, repeat vector, polarity, short window checked")
data=demag.measurements((root/"examples/eba24a.csv").read_bytes(),"eba24a")
refs=json.loads((root/"evidence/reference.json").read_text())
largest=0
for r in refs:
    f=demag.analyze(data,r["first"],r["last"],{})["fit"]
    for name,key in [("dec_deg","dec"),("inc_deg","inc"),("mad_deg","MAD"),("dang_deg","DANG")]:
        largest=max(largest,abs(f[name]-r[key]))
assert largest<1e-9
print("four real-data windows vs independent SVD; maximum absolute error (degrees):",largest)
