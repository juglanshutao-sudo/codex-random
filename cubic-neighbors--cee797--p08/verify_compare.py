"""Recompute the bundled steel comparison using SciPy directly on raw ANG data."""
import csv
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import scipy
from scipy.spatial.transform import Rotation


def verify():
    root = Path(__file__).parent
    path = root/'data/sdss.ang'
    digest = sha256(path.read_bytes()).hexdigest()
    assert digest == 'ac2fc2fc2b8c9c598703c96f9888677bccc9cd88cddd5e78735653fd5504e371'
    data = np.loadtxt(path)
    w,h = 117,100
    grid = np.arange(w*h).reshape(h,w)
    np.testing.assert_array_equal(data[:,3],np.tile(np.arange(w)*1.5,h))
    np.testing.assert_array_equal(data[:,4],np.repeat(np.arange(h)*1.5,w))
    phase = data[:,7].astype(int)
    rot = Rotation.from_euler('ZXZ',data[:,:3]).inv()
    group = Rotation.create_group('O')
    angle = np.full((len(data),4),np.nan)
    contact = np.zeros(len(data),dtype=bool)
    for a,b,to_b,to_a in [(grid[:,:-1],grid[:,1:],1,0),(grid[:-1],grid[1:],3,2)]:
        a,b = a.ravel(),b.ravel()
        same = phase[a] == phase[b]
        contact[a[~same]] = contact[b[~same]] = True
        a,b = a[same],b[same]
        theta = np.rad2deg((rot[b]*rot[a].inv()).reduce(left=group).magnitude())
        angle[a,to_b] = theta
        angle[b,to_a] = theta
    folder = root/'examples/steel-1-vs-5'
    with (folder/'pixels.csv').open() as stream:
        pixels = list(csv.DictReader(stream))
    meta = json.loads((folder/'summary.json').read_text())
    assert meta['input_sha256'] == digest
    assert len(pixels) == len(data)
    expected = np.column_stack((grid.ravel()%w, grid.ravel()//w, data[:,3:5],phase))
    observed = [[float(p[k]) for k in ('col','row','x','y','phase')] for p in pixels]
    np.testing.assert_array_equal(expected,observed)
    np.testing.assert_array_equal(contact,[p['zone']=='phase_contact' for p in pixels])
    reference = {}
    for label,threshold in [('low',meta['low_deg']),('high',meta['high_deg'])]:
        mask = angle <= threshold + 1e-10
        count = mask.sum(axis=1)
        np.testing.assert_array_equal(count,[int(p['support_'+label]) for p in pixels])
        total = np.where(mask,angle,0).sum(axis=1)
        kam = np.divide(total,count,out=np.full(total.shape,np.nan),where=count>0)
        actual = np.array([float(p['kam_'+label+'_deg'] or 'nan') for p in pixels])
        np.testing.assert_allclose(actual,kam,rtol=0,atol=2e-12,equal_nan=True)
        reference[label] = dict(supported=int((count>0).sum()),
                                max_abs_kam_error_deg=float(np.nanmax(abs(actual-kam))))
    names = ('left','right','up','down')
    max_angle_error = 0.
    for index,p in enumerate(pixels):
        gained = np.flatnonzero((angle[index] > meta['low_deg']+1e-10) &
                                (angle[index] <= meta['high_deg']+1e-10))
        assert p['added_directions'] == '|'.join(names[j] for j in gained)
        assert int(p['added_neighbors']) == len(gained)
        if gained.size:
            actual = np.array(list(map(float,p['added_angles_deg'].split('|'))))
            np.testing.assert_allclose(actual,angle[index,gained],rtol=0,atol=2e-12)
            max_angle_error = max(max_angle_error,float(np.max(abs(actual-angle[index,gained]))))
    return dict(scipy=scipy.__version__,input_sha256=digest,pixels=len(pixels),
                same_phase_undirected_edges=int(np.isfinite(angle).sum()//2),
                phase_contact_pixels=int(contact.sum()),results=reference,
                max_abs_added_edge_error_deg=max_angle_error)


if __name__ == '__main__':
    print(json.dumps(verify(),indent=2))
