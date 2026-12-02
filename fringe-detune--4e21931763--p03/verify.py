"""Check archived exposures against direct matrix least squares and a seeded regeneration."""
import argparse
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import numpy as np
from optics import analyze, observe, Settings
from experiment import sweep


def rows(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def check(folder):
    with np.load(folder/'raw_sweep.npz', allow_pickle=False) as bank:
        records = rows(folder/'sweep.csv')
        assert len(records) == 405
        for r in records:
            b, n = int(r['base_id']),int(r['noise_id'])
            raw = bank['clean'][b] + float(r['noise'])*bank['white'][n]
            cfg = Settings(**{k:float(r[k]) for k in ('step','span','harmonic','noise')},seed=int(r['seed']))
            gen, truth, _ = observe(cfg)
            np.testing.assert_array_equal(gen, raw)
            np.testing.assert_array_equal(truth, bank['truth_rad'][b])
    print('405 archived four-frame stacks regenerated exactly')
    # Independent fine grid. Residual is computed from a full design matrix at every step.
    for name in ['detuned','harmonic','flat']:
        files = folder/name
        report = json.loads((files/'result.json').read_text())
        with np.load(files/'frames.npz',allow_pickle=False) as bank:
            data, truth = bank['frames'], bank['truth_rad']
        frames = data.reshape(4,-1)
        degrees = np.linspace(60,120,1201)
        scores = []
        for deg in degrees:
            t = np.arange(4)*np.deg2rad(deg)
            x = np.column_stack([np.ones(4),np.cos(t),np.sin(t)])
            res = frames - x @ np.linalg.lstsq(x,frames,rcond=None)[0]
            scores.append(np.mean(np.sum(res*res,axis=0)))
        archived = np.array([float(r['projected_mse']) for r in rows(files/'profile.csv')])
        np.testing.assert_allclose(archived, scores[::10], atol=1e-15)
        if report['status']=='flat':
            assert max(scores)<1e-25 and report['step_hat_deg'] is None
            print(f'{name}: direct matrix profile flat to {max(scores):.2g} intensity squared')
        else:
            best = degrees[np.argmin(scores)]
            assert abs(best-report['step_hat_deg']) < .026
            print(f'{name}: 0.05-degree grid {best:.2f}, continuous fit {report["step_hat_deg"]:.5f}')
        with np.load(files/'maps.npz',allow_pickle=False) as maps:
            mask = maps['mask']
            for method in ('fixed','shared','known'):
                field = maps[method]
                if report[method+'_rmse_rad'] is None:
                    assert np.isnan(field).all()
                    continue
                assert np.isnan(field[~mask]).all()
                assert abs(np.sqrt(np.mean(field[mask]**2)) - report[method+'_rmse_rad'])<1e-15
    all_dark = analyze(np.zeros((4,2,2)), np.zeros((2,2)), 90)[0]
    assert all_dark['valid_pixels']==0 and all_dark['fixed_rmse_rad'] is None
    print('Exported masks and error maps reopened; empty coverage reported as missing')
    with tempfile.TemporaryDirectory() as staging:
        tmp = Path(staging)
        invalid = subprocess.run([sys.executable,'experiment.py','case','--step','121','--out',str(tmp/'custom')],capture_output=True,text=True)
        assert invalid.returncode==2 and 'step must' in invalid.stderr and not (tmp/'custom').exists()
        subprocess.run([sys.executable,'experiment.py','case','--step','101','--out',str(tmp/'custom')],check=True,stdout=subprocess.DEVNULL)
        assert json.loads((tmp/'custom'/'result.json').read_text())['step']==101
        print('CLI rejected 121° and recovered with 101° in same target')
        sweep(tmp/'sweep')
        fresh = rows(tmp/'sweep'/'sweep.csv')
        for x,y in zip(records,fresh,strict=True):
            for key in x:
                if key=='status' or not x[key]:
                    assert x[key]==y[key]
                else:
                    np.testing.assert_allclose(float(x[key]),float(y[key]),atol=1e-11,rtol=1e-9)
        print('Full replay within tolerance across all CSV columns')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input',nargs='?',type=Path,default=Path('evidence/v1'))
    check(parser.parse_args().input)
