"""Linear Gaussian filter with left covariance factors and fixed coordinates."""
import numpy as np
from scipy.linalg import cho_factor, cho_solve, solve_triangular

METHODS = ('qr', 'joseph', 'subtractive')


def validate(model):
    a = {k: np.asarray(model[k], dtype=np.float64) for k in ('x','F','H','L','G','V')}
    if a['x'].ndim != 1 or a['H'].ndim != 2 or a['G'].ndim != 2:
        raise ValueError("x must be a vector; H and G must be matrices")
    n, m = len(a['x']), len(a['H'])
    shapes = dict(F=(n,n), H=(m,n), L=(n,n), G=(n,a['G'].shape[1]), V=(m,m))
    if min(n,m)<1 or any(a[k].shape != shape for k,shape in shapes.items()):
        raise ValueError("incompatible F/H/L/G/V dimensions")
    if not all(np.isfinite(v).all() for v in a.values()):
        raise ValueError("nonfinite model value")
    if np.linalg.matrix_rank(a['V']) != m:
        raise ValueError("V must be full rank")
    return a


def factor(array):
    lower = np.linalg.qr(array.T, mode='r').T
    signs = np.signbit(lower.diagonal())
    lower[:, signs] *= -1
    return lower


class Tracker:
    def __init__(self, model, method, dtype, scale):
        if method not in METHODS or np.dtype(dtype) not in (np.float32,np.float64):
            raise ValueError("unknown filter or precision")
        a = validate(model)
        s = np.asarray(scale,dtype=float)
        if s.shape != a['x'].shape or not np.isfinite(s).all() or np.any(s<=0):
            raise ValueError("scale must contain one finite positive number per state")
        self.scale = s
        self.method = method
        self.dtype = np.dtype(dtype)
        self.x = (a['x']*s).astype(dtype)
        self.F = (s[:,None]*a['F']/s).astype(dtype)
        self.H = (a['H']/s).astype(dtype)
        self.G = (s[:,None]*a['G']).astype(dtype)
        self.V = a['V'].astype(dtype)
        L = (s[:,None]*a['L']).astype(dtype)
        self.C = L if method == 'qr' else L@L.T
        self.I = np.eye(len(s),dtype=dtype)

    def step(self, z):
        """Return encoded state, covariance, actual gain and measurement residual."""
        F,H,G,V = self.F,self.H,self.G,self.V
        z = np.asarray(z,dtype=self.dtype)
        if z.shape != (len(H),) or not np.isfinite(z).all():
            raise ValueError("observation shape or value is invalid")
        x = F@self.x
        innovation = z-H@x
        if self.method == 'qr':
            prior = factor(np.column_stack((F@self.C,G)))
            zeros = np.zeros((len(x),len(z)),dtype=self.dtype)
            joint = factor(np.block([[V,H@prior],[zeros,prior]]))
            m = len(z)
            K = solve_triangular(joint[:m,:m].T,joint[m:,:m].T).T
            self.C = joint[m:,m:].copy()
            P = self.C@self.C.T
        else:
            prior = F@self.C@F.T+G@G.T
            HP = H@prior
            S = HP@H.T+V@V.T
            K = cho_solve(cho_factor((S+S.T)*.5),HP).T
            A = self.I-K@H
            if self.method == 'joseph':
                KV = K@V
                P = A@prior@A.T+KV@KV.T
            else:
                P = A@prior
            self.C = (P+P.T)*.5
            P = self.C
        self.x = x+K@innovation
        return self.x,P,K,innovation
