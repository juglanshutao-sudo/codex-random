"""Verify closed-form mechanics and replay the fixed design matrix."""
from math import hypot
from arch import Arch, TOL, arc_path, load_sequence, true_roots


def dimensional_load(x, h):
    # a=0.5, EA=1, full span=1. Resolve actual rod force on the crown.
    l0 = hypot(.5, h)
    remaining = h*(1-x)
    length = hypot(.5, remaining)
    compression = (l0-length)/l0
    return 2*compression*remaining/length / (2*h)**3


def main():
    from check_folds import check
    check()
    f_error, k_error, balance, plane = 0., 0., 0., 0.
    checked = []
    for h in [.025,.075,.15]:
        a = Arch(h)
        for i in range(241):
            x = i/100
            f_error = max(f_error, abs(a.load(x)-dimensional_load(x,h)))
            step = 2e-6
            fd = (a.load(x+step)-a.load(x-step))/(2*step)
            k_error = max(k_error, abs(fd-a.tangent(x)))
        peak = a.load(a.peak_x)
        assert max(abs(a.tangent(x)) for x in [a.peak_x,2-a.peak_x]) < 1e-13
        for target,count in zip([.95*peak,peak,1.05*peak],[3,2,1]):
            roots=true_roots(a,target)
            assert len(roots)==count
            assert all(abs(dimensional_load(x,h)-target) < 1e-11 for x in roots)
        for ds in [.025,.07,.14]:
            path = arc_path(a,ds)
            assert all(q['status']=='converged' and q['forward']>0 for q in path)
            assert path[-1]['x']>=2.2
            assert all(b['x']>c['x'] for c,b in zip(path,path[1:]))
            balance=max(balance,max(abs(dimensional_load(q['x'],h)-q['p']) for q in path))
            plane=max(plane,max(q['plane'] for q in path))
        for inc in [.05,.12,.27]:
            end=load_sequence(a,inc)[-1]
            assert end['fraction']>1
            assert end['status']!='converged' or (end['segment']=='inverted' and end['jump'])
            checked.append(end['status'])
    assert f_error<1e-11 and k_error<1e-8 and balance < TOL and plane<TOL
    print(f"723 direct force projections, max error {f_error:.4g}")
    print(f"723 central tangent differences, max error {k_error:.4g}")
    print(f"9 path runs, max independent balance {balance:.4g}, max plane residual {plane:.4g}")
    print(f"9 load paths beyond first peak: {checked.count('converged')} remote roots, "
          f"{len(checked)-checked.count('converged')} stopped")
    print("3,2,1 distinct roots at each of 3 geometries, independently substituted")
    from check_energy import check as check_energy
    check_energy()


if __name__ == '__main__':
    main()
