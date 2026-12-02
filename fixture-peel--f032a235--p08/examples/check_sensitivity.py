"""Cross-check analytical local gains against four finite complex-matrix perturbations."""
from pathlib import Path
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from network import recover, PointError
from touchstone import read

def finite_difference(m,l,r,eps=1e-7):
    # For this complex-analytic map, four real coordinate perturbations give the
    # full 4x4 complex Jacobian. Central differences do not use its formula.
    columns=[]
    for k in range(4):
        excitation=np.zeros((2,2),complex)
        excitation.flat[k]=eps
        high=recover(m+excitation,l,r,{})
        low=recover(m-excitation,l,r,{})
        columns.append(((high-low)/(2*eps)).ravel())
    return np.linalg.norm(np.column_stack(columns),2)

if __name__=='__main__':
    gold=1/.03**2
    l=np.array([[0,.22],[.22,0]])
    r=np.array([[0,.03],[.03,0]])
    m=np.array([[.22**2*.3,.22*.03*.2],[0,-.03**2*.2]])
    diag={}
    recover(m,l,r,diag)
    measured=finite_difference(m,l,r)
    assert np.isclose(diag["noise_gain"],gold) and np.isclose(measured,gold)
    try: recover(m,l,r,{},max_noise_gain=100)
    except PointError as exc: assert 'noise gain' in str(exc)
    else: raise AssertionError("expected gate at gain 100")
    print(f'matched notch: analytic {gold:.6f}, reported {diag["noise_gain"]:.6f}, finite-difference {measured:.6f}, gate 100 rejected')
    bench=ROOT/'examples/bench'
    measured,left,right=(read(bench/p) for p in ('measured.s2p','ind.s2p','right.s2p'))
    print('frequency_hz,reported_gain,finite_difference_gain,relative_difference')
    for hz,m,l,r in zip(measured.hz,measured.s,left.s,right.s):
        r=r[::-1,::-1]
        diag={}
        recover(m,l,r,diag)
        numerical=finite_difference(m,l,r)
        rel=abs(diag['noise_gain']/numerical-1)
        assert rel<1e-7
        print(f'{hz},{diag["noise_gain"]:.9f},{numerical:.9f},{rel:.3g}')
