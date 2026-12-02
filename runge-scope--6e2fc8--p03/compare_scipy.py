"""Optional external oracle: SciPy's documented Runge example and controls."""
import numpy as np
import scipy
from scipy.interpolate import BarycentricInterpolator, FloaterHormannInterpolator

from interpolation import dot, make_basis, nodes


def main():
    # Same 15 points as the SciPy documentation, after mapping [-5,5] to [-1,1].
    q = np.linspace(-1,1,1000)
    print(f'SciPy {scipy.__version__} NumPy {np.__version__}; N=15 Q=1000')
    print('layout method max_abs_gap')
    for layout in ('uniform','lobatto'):
        xs = nodes(layout,15)
        ys = np.array([1/(1+25*x*x) for x in xs])
        for method,d in [('fh',0),('fh',3),('fh',14),('polynomial',14),('linear',1)]:
            if method=='fh':
                theirs = FloaterHormannInterpolator(xs,ys,d=d)(q)
            elif method=='polynomial':
                theirs = BarycentricInterpolator(xs,ys,rng=7)(q)
            else:
                theirs = np.interp(q,xs,ys)
            row = make_basis(xs,method,d)
            ours = np.array([dot(row(float(v)),ys) for v in q])
            gap = np.max(np.abs(ours-theirs))
            print(layout,method+str(d),f'{gap:.6g}')
            if gap > 1e-9:
                raise ValueError('cross-implementation discrepancy')


if __name__ == '__main__':
    main()
