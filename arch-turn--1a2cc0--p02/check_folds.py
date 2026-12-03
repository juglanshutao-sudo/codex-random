"""Exercise fold-adjacent loads through both the Newton and ramp interfaces."""
from math import nextafter, inf
from arch import Arch, newton, true_roots, load_sequence

def check():
    checked = 0
    for height in [.005, .025, .075, .15, .25]:
        arch = Arch(height)
        for sign, fold in [(1, arch.peak_x), (-1, 2-arch.peak_x)]:
            extreme = arch.load(fold)
            # Check representably distinct loads on both sides of each extremum.
            for outside in [extreme*(1+1e-12), nextafter(extreme, sign*inf)]:
                rejected = newton(arch, outside, fold)
                assert rejected['status'] == 'branch_infeasible' and not rejected['segment'], rejected
                other = newton(arch, outside, 2.4 if sign == 1 else -.4)
                assert other['status'] == 'converged'
                assert abs(other['x'] - true_roots(arch, outside)[0]) < 1e-8
                checked += 2
            exact = newton(arch, extreme, fold)
            assert exact['status'] == 'converged' and exact['x'] == fold
            inside = extreme*(1-1e-10)
            result = newton(arch, inside, fold)
            assert result['status'] != 'converged' and result['segment'] == '', result
            checked += 2
    for fraction in [.250000000001, .33333333334]:
        terminal = load_sequence(Arch(.075), fraction)[-1]
        assert terminal['status'] == 'branch_infeasible' and not terminal['jump'], terminal
        checked += 1
    print(f'{checked} branch, fold and ramp checks passed across 5 geometries.')

if __name__ == '__main__':
    check()
