"""Pre-implementation reference experiment. Requires nibabel 5.3.2, numpy."""
from pathlib import Path
from itertools import product
import hashlib
import nibabel as nib
import numpy as np

q = np.diag([2., 3., 4., 1.])
s = q.copy()
s[:3, 3] = [3, 4, 0]
corners = np.array(list(product((0, 3), (0, 2), (0, 1))))
q_pts = nib.affines.apply_affine(q, corners)
s_pts = nib.affines.apply_affine(s, corners)
dist = np.linalg.norm(q_pts - s_pts, axis=1)
assert (dist == 5).all()
print("manual fixture: corner count", len(dist), "distances", dist.tolist())
print("last q / s", q_pts[-1].tolist(), s_pts[-1].tolist())
original = Path(nib.__file__).parent / "tests/data/example4d.nii.gz"
hdr = nib.load(original).header
q = hdr.get_qform()
s = hdr.get_sform()
corners = list(product(*[(0, int(n)-1) for n in hdr.get_data_shape()[:3]]))
dist = np.linalg.norm(nib.affines.apply_affine(q, corners) - nib.affines.apply_affine(s, corners), axis=1)
print("nibabel", nib.__version__, "original sha256", hashlib.sha256(original.read_bytes()).hexdigest())
print("upstream shape", hdr.get_data_shape(), "codes", int(hdr['qform_code']), int(hdr['sform_code']), "qfac", hdr['pixdim'][0])
print("upstream max mm", float(dist.max()), "witness", corners[dist.argmax()])
