"""Independent design-matrix evaluation of every expanded archived row; no estimator imports."""
import argparse
import csv
from pathlib import Path
import numpy as np


def matrix(deg):
    time = np.arange(4)*np.deg2rad(deg)
    return np.column_stack((np.ones(4),np.cos(time),np.sin(time)))


def verify(path):
    records = list(csv.DictReader((path/'centers.csv').open()))
    with np.load(path/'raw_centers.npz',allow_pickle=False) as bank:
        base, truth, white = [bank[k] for k in ('clean','truth_rad','white')]
        meta, seeds = bank['base_center_span_h'],bank['seeds']
    grid = np.linspace(60,120,1201)
    # One independent SVD per grid point. Left null vector produces the
    # full least-squares residual norm after projection on each raw pixel.
    normals = np.array([np.linalg.svd(matrix(d),full_matrices=True)[0][:,-1] for d in grid])
    diffs, counts, flats = [], {}, []
    assert len(records)==936 and base.shape==(156,4,16,24)
    for r in records:
        n,b = int(r['noise_id']),int(r['base_id'])
        noise,center,span,h = (float(r[k]) for k in ('noise','center','span','harmonic'))
        assert tuple(meta[b])==(center,span,h) and seeds[n]==int(r['seed'])
        ident = (b,n,noise)
        assert ident not in counts
        counts[ident]=1
        y=(base[b]+noise*white[n]).reshape(4,-1)
        phi=truth[b].ravel()
        norm=np.sqrt(np.mean(np.var(y,axis=0)))
        q=np.mean((normals@y)**2,axis=1)
        degree_grid = grid[np.argmin(q)]
        mask=np.abs((y[0]-y[2])+1j*(y[3]-y[1]))>=.18
        assert mask.sum()==int(r['valid_pixels'])
        if r['status']=='flat':
            assert max(q) < 1e-24 and float(r['near_optimal_width_deg'])==60
            flats.append(center)
            continue
        hat=float(r['step_hat_deg'])
        diffs.append(abs(hat-degree_grid))
        assert diffs[-1]<.0251
        X=matrix(hat)
        betas=np.linalg.lstsq(X,y,rcond=None)[0]
        residual=y-X@betas
        loss=np.mean(np.sum(residual**2,axis=0))
        np.testing.assert_allclose(np.sqrt(loss)/norm,float(r['residual_fraction']),atol=1e-12)
        accepted=grid[::10][q[::10]<=loss+(.01*norm)**2]
        width=np.ptp(np.append(accepted,hat))
        np.testing.assert_allclose(float(r['near_optimal_width_deg']),width,atol=1e-10)
        phase=np.angle(betas[1]-1j*betas[2])
        error=np.angle(np.exp(1j*(phase[mask]-phi[mask])))
        nominal=np.angle((y[0]-y[2])+1j*(y[3]-y[1]))
        fixed_error=np.angle(np.exp(1j*(nominal[mask]-phi[mask])))
        gain=np.sqrt(np.mean(fixed_error**2))-np.sqrt(np.mean(error**2))
        np.testing.assert_allclose(gain,float(r['paired_gain_rad']),atol=1e-12)
        np.testing.assert_allclose(np.angle(np.mean(np.exp(1j*error))),float(r['shared_circular_bias_rad']),atol=1e-12)
    assert sorted(flats)==[-153,27]
    print(f'{len(records)} unique cases, {len(diffs)} nonflat fits; max distance to independent 0.05-degree grid {max(diffs):.8f} deg')
    print(f'Direct matrix RMS ratio, signed circular bias, mask, gain and width agree; exact flat centers {sorted(flats)}')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path,nargs='?',default=Path('evidence/v3'))
    verify(p.parse_args().folder)
