"""Independent metrics from packed pixels; discrete Gaussian via explicit symmetric padding."""
import csv
import json
import sys
from pathlib import Path
import numpy as np

project = Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[2]
folder = project/'evidence/study'
data = np.load(folder/'rasters.npz')
cells = list(csv.DictReader((folder/'measurements.csv').open()))
k = np.exp(-np.arange(-8,9)**2 / 8.0)
k /= k.sum()
def smooth(err):
    for axis in (0,1):
        err = np.apply_along_axis(lambda v: np.convolve(np.pad(v,8,mode='symmetric'), k, mode='valid'), axis, err)
    return err

def rmse(v):
    return np.sqrt(np.mean(v*v))

largest_error = 0
bias = 0
carry_match = 0
primary = {}
edge_models = {}
for cell in cells:
    name, h, phase, mode = cell['target'],int(cell['strip']),int(cell['phase']),cell['mode']
    src = data['src_'+name]
    packed = data[f'{name}_{h}_{phase}_{mode}']
    if mode == 'carry':
        carry_match += int(np.array_equal(packed, data['full_'+name]))
    dots = np.unpackbits(packed,axis=1,count=src.shape[1])
    err = dots - src.astype(float)/255
    filtered = smooth(err)
    joins = [s for s in range(phase or h,len(src),h) if 8 <= s < len(src)-8]
    bands = np.concatenate([filtered[s:s+4,8:-8] for s in joins])
    seam = rmse(bands)
    largest_error=max(largest_error, abs(seam-float(cell['seam_rmse'])),
                      abs(err.mean()-float(cell['signed_mean'])))
    if h==16 and phase==0 and name=='edge':
        # Webb's default ideal reference is unblurred; compare it on a non-flat field.
        visible = smooth(dots.astype(float)) - src.astype(float)/255
        edge_models[mode] = [seam, rmse(np.concatenate([visible[s:s+4,8:-8] for s in joins]))]
    if h==16 and name.startswith('flat-'):
        # Equally sized +8..+11 middle-band controls. Keep identical joins away from padding.
        matched = [s for s in joins if s+11+8<len(src)]
        n = np.concatenate([filtered[s:s+4,8:-8] for s in matched])
        middle = np.concatenate([filtered[s+8:s+12,8:-8] for s in matched])
        primary[name,phase,mode] = [seam,rmse(n),rmse(middle)]
        if mode=='reset':
            bias = max(bias, abs(err.mean()))

effect=[]; seam_minus_middle=[]
for name, phase, mode in primary:
    if mode=='reset':
        r = primary[name,phase,'reset']
        c = primary[name,phase,'carry']
        effect.append(r[0]/c[0]-1)
        seam_minus_middle.append((name,phase,100*((r[1]-c[1])-(r[2]-c[2]))))
print(json.dumps(dict(cells=len(cells), matched_carry=carry_match, max_metric_difference=largest_error,
    edge_filtered_residual_and_unblurred_target=edge_models, primary_median_relative=float(np.median(effect)), worst_abs_bias=float(bias),
    seam_minus_mid_change_pp_median=float(np.median([x[2] for x in seam_minus_middle])),
    seam_minus_mid_positive=sum(int(x[2]>0) for x in seam_minus_middle),
    minimum=min(seam_minus_middle,key=lambda x:x[2]), maximum=max(seam_minus_middle,key=lambda x:x[2])), indent=2))
