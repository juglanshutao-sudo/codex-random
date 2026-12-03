"""Independent scalar bilinear evaluator over exported unique byte recipes."""
import csv
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
from PIL import Image
from colorimetry import lab_to_rgb, rgb_to_lab, de00

chart=ROOT/'examples/tr006/patches.csv'
folder=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'examples/demo/separation'
art = np.asarray(Image.open(ROOT/'examples/demo/soundings.png'))
metadata=json.loads((folder/'report.json').read_text())
with chart.open() as f:
    vals={(float(r['first_pct']),float(r['second_pct'])):np.array([float(r[k]) for k in ('L','a','b')])
          for r in csv.DictReader(f) if r['role']=='fit'}
axes=[sorted({p[i] for p in vals}) for i in (0,1)]
def forward(c,m):
    edges=[]
    for v,axis in zip([c,m],axes):
        v = min(100,v)
        end=max(1,int(np.searchsorted(axis,v)))
        lo,hi=axis[end-1:end+1]
        edges.append((lo,hi,(v-lo)/(hi-lo)))
    (l,h,t),(d,u,s)=edges
    return ((1-t)*(1-s)*vals[l,d]+t*(1-s)*vals[h,d]+(1-t)*s*vals[l,u]+t*s*vals[h,u])

planes=[]
for k in (1,2):
    with Image.open(folder/f'plate-{k}.png') as im:
        assert im.mode=='L' and list(im.size)==metadata['size_wh']
        assert np.allclose(im.info['dpi'], metadata['dpi_xy'],atol=.02)
        planes.append(255-np.array(im).astype(int))
codes=np.stack(planes,axis=-1)
pairs,ids=np.unique(codes.reshape(-1,2),axis=0,return_inverse=True)
lab=np.array([forward(*(p*(100/255))) for p in pairs])[ids].reshape(art.shape)
proof=lab_to_rgb(lab)
err=de00(rgb_to_lab(art),lab)
delta=float(np.abs(err-np.asarray(Image.open(folder/'deltaE00.tif'))).max())
pix=int(np.abs(proof.astype(int)-np.asarray(Image.open(folder/'proof.png')).astype(int)).max())
maxink=float(codes.sum(axis=-1).max()*100/255)
assert pix==0 and delta<1e-4 and maxink<=metadata['ink_limit_pct']+1e-9
# Recompute lattice min independently of separation pipeline. Scalar interpolation for each recipe.
axis=np.rint(np.linspace(0,255,metadata['grid_levels'])).astype(int)
grid=np.array([forward(c*100/255,m*100/255) for c in axis for m in axis
               if (c+m)*100<=255*metadata['ink_limit_pct']])
swatches,back=np.unique(art.reshape(-1,3),axis=0,return_inverse=True)
minimum=np.array([de00(rgb_to_lab(s),grid).min() for s in swatches])[back].reshape(err.shape)
mask=minimum>metadata['threshold_de00']
mask_errors=int(np.count_nonzero(mask!=(np.asarray(Image.open(folder/'outside.png'))!=0)))
assert mask_errors==0 and int(mask.sum())==metadata['outside_pixels']
assert (err<=minimum+metadata['tie_tolerance_de00']+1e-7).all()
print(f'{art.shape[1]}x{art.shape[0]}: {len(pairs)} exported recipes, max TAC {maxink:.5f}%, proof max RGB difference {pix}, TIFF max ΔE discrepancy {delta:.8f}, mask differences {mask_errors}, {len(grid)} feasible recipes; tolerance respected at every pixel')
