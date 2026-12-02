"""Finite-grid error propagators for rotated, anisotropic diffusion."""
from dataclasses import dataclass
import math
import numpy as np
from scipy.linalg.lapack import dpttrf, dpttrs

METHODS = ("point", "line-x", "line-y")


@dataclass(frozen=True)
class Grid:
    n: int
    stretch: float = 1.0   # hy / hx; hx = 1, dimensionless operator
    contrast: float = 1.0  # major/minor material eigenvalue
    angle: float = 0.0     # major axis counterclockwise from +x

    def __post_init__(self):
        if self.n < 3 or self.n > 255:
            raise ValueError("n must be in [3, 255]")
        if not all(map(math.isfinite, (self.stretch, self.contrast, self.angle))):
            raise ValueError("parameters must be finite")
        if not 1/256 <= self.stretch <= 256 or not 1 <= self.contrast <= 1e6:
            raise ValueError("stretch must be in [1/256, 256], contrast in [1, 1e6]")

    @property
    def weights(self):
        # Reduce angles exactly at multiples of 90 to keep five-point cases exact.
        t = math.radians(self.angle % 180)
        c, s = (0., 1.) if self.angle % 180 == 90. else (math.cos(t), math.sin(t))
        k = self.contrast - 1
        a = 1 + k*c*c
        b = (1 + k*s*s) / self.stretch**2
        # Coefficient of -(u_NE+u_SW-u_NW-u_SE) in -2*Kxy*u_xy.
        cross = (k*c*s) / (2*self.stretch)
        return a, b, cross


def mode(n, p, q):
    if not 1 <= p <= n or not 1 <= q <= n:
        raise ValueError("mode indices must lie in [1,n]")
    phase = np.arange(1, n+1) * (np.pi/(n+1))
    return np.outer(np.sin(q*phase), np.sin(p*phase)) * (2/(n+1))


def norm(u):
    return float(np.sqrt(np.sum(u*u)))


class Relax:
    """Weighted parallel block Jacobi. Leading array dimensions are batches."""
    def __init__(self, grid, method, omega=2/3):
        if method not in METHODS or not 0 < omega <= 1:
            raise ValueError("unknown method or omega outside (0,1]")
        self.grid, self.method, self.omega = grid, method, omega
        self.a, self.b, self.cross = grid.weights
        self.diag = 2*(self.a+self.b)
        n = grid.n
        if method != "point":
            off = self.a if method == "line-x" else self.b
            self.d, self.e, info = dpttrf(np.full(n, self.diag), np.full(n-1, -off))
            if info:
                raise ArithmeticError(f"tridiagonal factorization failed at {info}")

    def apply(self, u):
        v = np.pad(u, [(0,0)]*(u.ndim-2) + [(1,1),(1,1)])
        eastwest = v[...,1:-1,2:] + v[...,1:-1,:-2]
        northsouth = v[...,2:,1:-1] + v[...,:-2,1:-1]
        out = self.diag*u - self.a*eastwest - self.b*northsouth
        if self.cross:
            diagonal = (v[...,2:,2:] + v[...,:-2,:-2]) - (v[...,2:,:-2] + v[...,:-2,2:])
            out -= self.cross*diagonal
        return out

    def step(self, u):
        au = self.apply(u)
        if self.method == "point":
            z = au / self.diag
        else:
            lines = au if self.method == "line-x" else au.swapaxes(-2,-1)
            n = self.grid.n
            rhs = np.asfortranarray(lines.reshape(-1,n).T)
            z, info = dpttrs(self.d, self.e, rhs, overwrite_b=True)
            if info:
                raise ArithmeticError(f"tridiagonal solve failed at {info}")
            z = z.T.reshape(lines.shape)
            if self.method == "line-y":
                z = z.swapaxes(-2,-1)
        return u - self.omega*z

    def work(self):
        """Scalar arithmetic ledger for one n*n field, geometry setup excluded."""
        n = self.grid.n
        # Diagonal scale, 2 neighbour pair sums, 2 scales, 2 subtractions.
        stencil = 7 + (5 if self.cross else 0)
        # Per line: two triangular recurrences of length n-1 and n divisions.
        inverse = n*n if self.method == "point" else n*(4*(n-1)+n)
        setup = 0 if self.method == "point" else 3*(n-1)
        return setup, (stencil+2)*n*n + inverse


def signed_symbol(grid, method, p, q, omega=2/3):
    a,b,cross = grid.weights
    if cross:
        raise ValueError("sine modes are not eigenvectors of the mixed derivative")
    x, y = np.cos(np.pi*np.asarray(p)/(grid.n+1)), np.cos(np.pi*np.asarray(q)/(grid.n+1))
    d = 2*(a+b)
    den = d if method=="point" else d-2*(a*x if method=="line-x" else b*y)
    return 1 - omega*(d-2*a*x-2*b*y)/den


def exact_high(grid, method, omega=2/3):
    n = grid.n
    q,p = np.ogrid[1:n+1,1:n+1]
    mu = abs(signed_symbol(grid,method,p,q,omega))
    high = (p*2 >= n+1) | (q*2 >= n+1)
    flat = np.argmax(np.where(high,mu,-1))
    iy,ix = np.unravel_index(flat, (n,n))
    return float(mu[iy,ix]), int(ix+1), int(iy+1)
