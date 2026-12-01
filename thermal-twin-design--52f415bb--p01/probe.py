"""V0: compare noiseless resolution, Jacobian rank, and local uncertainty."""
import json
import numpy as np
from scipy.optimize import least_squares


def probe():
    t = np.geomspace(.05, 20., 12)
    output = []
    for slow in (6., 1.2, 1.):
        def curve(p):
            fast, late = np.exp(p[:2]); w = p[2]
            return w*np.exp(-t/fast) + (1-w)*np.exp(-t/late)
        truth = np.array([0., np.log(slow), .43]); y = curve(truth)
        fit = least_squares(lambda p: curve(p)-y, [-.1, np.log(slow*1.2), .36],
                            bounds=([np.log(.2),np.log(.2),0.],[np.log(32.),np.log(32.),1.]),
                            gtol=1e-14, ftol=1e-14, xtol=1e-14)
        a, b = np.exp(-t), np.exp(-t/slow)
        J = np.column_stack([.43*t*a, .57*t/slow*b, a-b]); singular=np.linalg.svd(J,compute_uv=False)
        output.append(dict(slow=slow, rank=int(np.linalg.matrix_rank(J)), singular_values=singular.tolist(),
                           fitted=sorted(np.exp(fit.x[:2]).tolist()),curve_rmse=float(np.sqrt(np.mean(fit.fun**2)))))
    return output

if __name__=='__main__': print(json.dumps(probe(),indent=2))
