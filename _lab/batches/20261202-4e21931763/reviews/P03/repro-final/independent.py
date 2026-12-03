"""Test analytical non-identifiability beyond the committed center scan using independent QR."""
import json, subprocess, sys, tempfile
from pathlib import Path
import numpy as np

def matrix(d):
    angle = np.deg2rad(d)*np.arange(4)
    return np.stack([np.ones(4),np.cos(angle),np.sin(angle)],axis=1)

for step in (78.,117.):
    for center in (-1.5*step,180.-1.5*step):
        for offset in (0.,1.):
            with tempfile.TemporaryDirectory() as tmp:
                output=json.loads(subprocess.check_output([sys.executable,'experiment.py','case',
                    '--step',str(step),'--center',str(center+offset),'--span','0','--harmonic','0',
                    '--noise','0','--out',tmp]))
                with np.load(Path(tmp)/'frames.npz') as f:
                    obs=f['frames'].reshape(4,-1)
            grid=np.arange(60,120.001,.25)
            residual=[]
            for deg in grid:
                normal=np.linalg.qr(matrix(deg),mode='complete')[0][:,-1]
                residual.append(np.sqrt(np.mean((normal @ obs)**2)))
            if not offset:
                assert max(residual)<2e-14 and output['status']=='flat'
                assert output['near_optimal_width_deg']==60 and output['step_hat_deg'] is None
            else:
                assert grid[np.argmin(residual)]==step
                assert abs(output['step_hat_deg']-step)<1e-9
            print('true',step,'center',center+offset,'span 0','maximum direct RMS',f'{max(residual):.3g}',
                  'status',output['status'],'fitted',output['step_hat_deg'])
