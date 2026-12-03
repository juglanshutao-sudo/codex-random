"""Inverse scoring against a denser published CM reference, both methods same TAC."""
import csv
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
from scipy.interpolate import RegularGridInterpolator
from colorimetry import de00, lab_to_rgb, rgb_to_lab
from inkmodel import Model, invert, stats

model=Model(ROOT/'examples/tr006/condition.json',ROOT/'examples/tr006/patches.csv')
rows=model.rows
reference={xy:lab for role,xy,lab,_ in rows if role!='repeat'}
dense=[0,10,20,30,40,55,70,85,100]
oracle=RegularGridInterpolator((dense,dense),np.array([[reference[x,y] for y in dense] for x in dense]))
levels,limit=33,160
recipes,palette=model.palette(levels,limit)
hold=[r for r in rows if r[0]=='holdout']
# Directly scored against the original Lab targets; both receive the same clipped display interpretation.
target_lab=np.array([r[2] for r in hold])
rgb=lab_to_rgb(target_lab)
target_from_file=rgb_to_lab(rgb)
sel,_=invert(target_from_file,recipes,palette,.25)
inverse=recipes[sel].astype(float)
# Red and green inverse-channel baseline. Nearest feasible lattice recipe in byte CM space
# applies the same limit and quantization as the calibrated method, with a stable minimum-ink tie.
raw=255-rgb[:,:2].astype(float)
base=recipes[np.argmin(((raw[:,None,:]-recipes[None,:,:])**2).sum(axis=-1),axis=1)]
def score(code):
    return de00(target_lab,oracle(code.astype(float)*(100/255)))
a,b=score(inverse),score(base)
result=ROOT/'docs/evidence'
with (result/'heldout.csv').open('w',newline='') as f:
    w=csv.writer(f)
    w.writerow('id actual_C actual_M target_L target_a target_b inverse_C_byte inverse_M_byte generic_C_byte generic_M_byte inverse_de00 generic_de00'.split())
    for r,ia,ba,ea,eb in zip(hold,inverse,base,a,b):
        w.writerow([r[3],*r[1],*r[2],*map(int,ia),*map(int,ba),round(ea,5),round(eb,5)])
print(json.dumps({'evaluator':'published 9x9 CM reference bilinear interpolation; no new press run',
      'limit_pct':limit,'levels':levels,'heldout':len(a),'heldout_nominal_above_limit':sum(sum(r[1])>limit for r in hold),
      'inverse_on_rgb_target':stats(a),'generic_inverse_RG':stats(b),'repeat_print':None},indent=2))
