"""High-precision block GLS used when cell covariance exceeds a binary64 guard."""
import mpmath as mp
import numpy as np


class PrecisionGLS:
    def __init__(self, frame):
        self.blocks = []
        # Carry the decimal ICC seen at the public API into every covariance term.
        with mp.workdps(80):
            rho = mp.mpf(str(frame.cal.rho))
            decay = mp.mpf(str(frame.cal.decay))
            for cluster in np.unique(frame.c):
                indices = np.flatnonzero(frame.c == cluster)
                p = frame.p[indices].tolist()
                m = frame.cal.sizes[cluster, p].tolist()
                v = mp.matrix(len(p))
                for i, ti in enumerate(p):
                    for j, tj in enumerate(p):
                        v[i,j] = rho * decay**abs(ti-tj)
                    v[i,i] += (1-rho)/m[i]
                self.blocks.append((indices.tolist(), v**-1))

        # Remove absent period dummies; centered linear time reduces to a constant
        # if just one period is observed. All retained columns are independent.
        z = frame.z
        if frame.model == "period":
            z = z[:, np.any(z, axis=0)]
        elif frame.model == "linear" and len(np.unique(frame.p)) == 1:
            z = z[:, :1]
        self.basis = z.astype(int)

    def fit(self, x):
        with mp.workdps(80):
            design = mp.matrix(np.column_stack([self.basis,x]).astype(int).tolist())
            weighted = mp.matrix(design.rows, design.cols)
            for indices, precision in self.blocks:
                first, stop = indices[0], indices[-1]+1
                weighted[first:stop,:] = precision * design[first:stop,:]
            gram = design.T * weighted
            target = mp.matrix(design.cols,1)
            target[design.cols-1] = 1
            direction = mp.lu_solve(gram,target)
            info = 1 / direction[design.cols-1]
            weights = np.array([float(v) for v in weighted * direction])
            return float(info), float(info / gram[design.cols-1, design.cols-1]), weights
