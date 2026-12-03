"""Small delay test. Both budgets use at most 32 transform queries."""
import mpmath as mp

mp.mp.dps = 50
print("model,time,algorithm,n_calls,estimate")
for name, unshifted in [
    ("jump", lambda s: 1 / s),
    ("ramp", lambda s: 1 / s**2),
    ("ring", lambda s: 12 / ((s + mp.mpf("0.5"))**2 + 144)),
]:
    for t in ("0.9", "1.0", "1.1"):
        for method, degree in (("talbot", 32), ("dehoog", 15), ("stehfest", 32)):
            points = []
            def delayed(s):
                points.append(s)
                return mp.exp(-s) * unshifted(s)
            value = mp.invertlaplace(delayed, mp.mpf(t), method=method, degree=degree)
            print(name, t, method, len(points), mp.nstr(value, 10), sep=",")
