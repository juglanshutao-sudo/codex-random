"""Generalized spectrum of dense point/line Jacobi splitting, assembled via Kronecker products."""
import numpy as np
from scipy.linalg import eigvalsh

def measure(n,stretch,angle,contrast):
    angle=np.deg2rad(angle)
    c,s=np.cos(angle),np.sin(angle)
    xx=1+(contrast-1)*c*c
    yy=(1+(contrast-1)*s*s)/stretch**2
    xy=(contrast-1)*c*s/stretch
    u=np.diag(np.ones(n-1),1)
    eye=np.eye(n); D=2*eye-u-u.T; skew=(u-u.T)/2
    A=xx*np.kron(eye,D)+yy*np.kron(D,eye)-2*xy*np.kron(skew,skew)
    M0=2*(xx+yy)*np.eye(n*n)
    for axis,M in (("point",M0),("line-x",M0-xx*np.kron(eye,u+u.T)),("line-y",M0-yy*np.kron(u+u.T,eye))):
        lam=eigvalsh(A,M)
        rho=np.max(np.abs(1-(2/3)*lam))
        print(f"{n=} {stretch=} angle={np.rad2deg(angle):g} {contrast=} {axis} rho={rho:.12g}")
for stretch,angle,contrast in ((8,0,1),(1,22.5,64),(1,90,64)):
    measure(7,stretch,angle,contrast)
