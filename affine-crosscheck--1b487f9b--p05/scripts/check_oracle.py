"""Compare the shipped implementation against nibabel on upstream and local files."""
from itertools import product
from pathlib import Path
import hashlib
import json
import sys

import nibabel as nib
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from crosscheck import inspect

upstream = Path(nib.__file__).parent/'tests/data/example4d.nii.gz'
assert hashlib.sha256(upstream.read_bytes()).hexdigest()=='42097dfbab9d2a036b41ae5c97a359591cf2cf5c3f8dc6ca6455c0b8a7f22696'
h=nib.load(upstream).header
geometry=dict(dim=list(map(int,h.get_data_shape())),pixdim=h['pixdim'].tolist(),
              xyzt_units=int(h['xyzt_units']),qform_code=int(h['qform_code']),sform_code=int(h['sform_code']),
              quatern_bcd=[float(h['quatern_'+c]) for c in 'bcd'],
              qoffset=[float(h['qoffset_'+c]) for c in 'xyz'],srow=[h['srow_'+c].tolist() for c in 'xyz'])
if '--extract' in sys.argv:
    print(json.dumps(geometry,indent=2))
    raise SystemExit
assert geometry==json.loads((ROOT/'samples/example4d-geometry.json').read_text())
print('nibabel',nib.__version__)
for f in [upstream,*sorted((ROOT/'samples').glob('*.nii*'))]:
    h=nib.load(f).header
    r=inspect(f)
    errors=[]
    for key in ('q','s'):
        aff,code=getattr(h,'get_'+key+'form')(coded=True)
        assert int(code)==r[key+'form']['code']
        err=np.max(np.abs(aff-np.array(r[key+'form']['matrix'])))
        pts=[v['ijk'] for v in r['corners']]
        corners_mm=np.array([v[key] for v in r['corners']])*r['mm_per_unit']
        corner_err=np.max(np.abs(nib.affines.apply_affine(aff,pts)*r['mm_per_unit']-corners_mm))
        assert err*r['mm_per_unit']<0.0001 and corner_err<0.0001
        errors.append([float(err),float(corner_err)])
    print(f.name,'max absolute element (native), corner component (mm) per form',errors)
