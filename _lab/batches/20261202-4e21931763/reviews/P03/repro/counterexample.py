"""Change the center of the narrow phase field and directly grid-fit the stored exposures."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path
import numpy as np

with tempfile.TemporaryDirectory() as tmp:
    cli = json.loads(subprocess.check_output([sys.executable, 'experiment.py', 'case',
        '--step', '102', '--center', '45', '--harmonic', '0.14', '--span', '0.12',
        '--noise', '0', '--seed', '17', '--out', tmp]))
    with np.load(Path(tmp)/'frames.npz') as stack:
        y, truth = stack['frames'].reshape(4,-1), stack['truth_rad'].ravel()

def fit(degrees):
    angle = np.deg2rad(degrees)*np.arange(4)
    design = np.stack([np.ones(4),np.cos(angle),np.sin(angle)],axis=1)
    beta = np.linalg.pinv(design) @ y
    eps = y-design@beta
    residual = np.sqrt(np.mean(np.sum(eps**2,axis=0)))
    return residual, np.arctan2(-beta[2],beta[1])

grid = np.linspace(60,120,1201)
minimum = float(min(grid, key=lambda d:fit(d)[0]))
loss, fitted = fit(minimum)
mask = np.hypot(y[3]-y[1], y[0]-y[2])>=0.18

def rmse(phi):
    error=np.angle(np.exp(1j*(phi-truth)))[mask]
    return np.sqrt(np.mean(error**2))

fixed_error = rmse(fit(90.)[1])
shared_error = rmse(fitted)
reference = [cli[k] for k in ('step_hat_deg','profile_residual_rms','fixed_rmse_rad','shared_rmse_rad')]
assert np.allclose([minimum,loss,fixed_error,shared_error],reference,atol=1e-10)
assert loss < .01 and shared_error - fixed_error > .5 and minimum == 60
print('true step 102; center +45; span 0.12; second harmonic 0.14; no noise')
print('direct 0.05-degree grid step',minimum,'residual',loss,'masked pixels',int(mask.sum()))
print('fixed RMSE',fixed_error,'shared RMSE',shared_error,'gain',fixed_error-shared_error)
print('all four quantities independently matched the CLI')
