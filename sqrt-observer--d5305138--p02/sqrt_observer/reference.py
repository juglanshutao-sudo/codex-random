"""Independent arbitrary-precision covariance recursion, no NumPy filter calls."""
import mpmath as mp
import numpy as np


def reference(model, observations):
    with mp.workdps(70):
        def matrix(value):
            return mp.matrix(np.asarray(value,dtype=float).tolist())
        x,F,H,L,G,V = [matrix(model[k]) for k in ('x','F','H','L','G','V')]
        P,Q,R = L*L.T,G*G.T,V*V.T
        rows = []
        for z in observations:
            x = F*x
            prior = F*P*F.T+Q
            B = H*prior
            S = B*H.T+R
            K = mp.matrix([list(mp.lu_solve(S,B[:,j])) for j in range(B.cols)])
            x = x+K*(matrix(z)-H*x)
            P = prior-K*B
            rows.append((np.array(list(x),float),np.array(P.tolist(),float),np.array(K.tolist(),float)))
        return rows
