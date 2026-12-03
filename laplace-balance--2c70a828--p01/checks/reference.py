"""Independent same-degree checkpoints and complex-contour controls from mpmath."""
import json
import mpmath as mp
mp.mp.dps = 75
functions = {
    'decay': (lambda s: 1/(s+1), lambda t: mp.exp(-t)),
    'double_pole': (lambda s: 1/(s+1)**2, lambda t: t*mp.exp(-t)),
    'sine': (lambda s: 1/(s*s+1), mp.sin),
}
rows = []
for name,(transform, inverse) in functions.items():
    for time in ['0.25', '1', '4', '8']:
        t = mp.mpf(time)
        reference = inverse(t)
        contour = mp.invertlaplace(transform,t,method='dehoog',degree=50)
        for order in (8,16,24,32,40):
            by_library = mp.invertlaplace(transform,t,method='stehfest',degree=order)
            rows.append(dict(name=name,time=time,order=order,analytic=mp.nstr(reference,58),dehoog_50=mp.nstr(contour,58),mpmath_stehfest=mp.nstr(by_library,52)))
print(json.dumps(dict(mpmath=mp.__version__,description='mpmath sets its internal Stehfest precision from degree; low-order results carry fewer than the displayed digits.',rows=rows),indent=2))
