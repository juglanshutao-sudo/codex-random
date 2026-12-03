"""Independent dense finite differences and block solves on small grids."""
import csv
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from scipy.linalg import solve
from scipy.fft import dstn
from scipy.linalg import svdvals
from spectrum import measure
from subspace import analyze,high_basis
from study import study
from axis import Grid, Relax, METHODS, mode, signed_symbol


def dense_matrix(grid):
    n = grid.n
    h = grid.stretch
    direction = np.array([np.cos(np.deg2rad(grid.angle)),np.sin(np.deg2rad(grid.angle))])
    tensor = np.eye(2)+(grid.contrast-1)*np.outer(direction,direction)
    eye = np.eye(n)
    lap = 2*eye-np.eye(n,k=-1)-np.eye(n,k=1)
    deriv = .5*(np.eye(n,k=1)-np.eye(n,k=-1))
    return (tensor[0,0]*np.kron(eye,lap) + tensor[1,1]*np.kron(lap,eye)/h**2
            - 2*tensor[0,1]*np.kron(deriv,deriv)/h)


def dense_block(A, n, name):
    ids=np.arange(n*n)
    if name=="point":
        keep = ids[:,None]==ids[None,:]
    else:
        line = ids//n if name == "line-x" else ids%n
        keep = line[:,None]==line[None,:]
    return A*keep


class Checks(unittest.TestCase):
    def test_dense_oracle(self):
        rng=np.random.default_rng(618)
        for g in (Grid(7,8),Grid(5,.25,64,22.5),Grid(7,2,64,45),Grid(5,1,64,90)):
            A=dense_matrix(g)
            self.assertGreater(np.linalg.eigvalsh(A).min(),0)
            u=rng.normal(size=(2,g.n,g.n))
            for name in METHODS:
                s=Relax(g,name)
                block=dense_block(A,g.n,name)
                for i,v in enumerate(u):
                    expected=(v.ravel()-(2/3)*solve(block,A@v.ravel(),assume_a="pos"))
                    np.testing.assert_allclose(s.step(u)[i].ravel(),expected,atol=3e-13)

    def test_all_sine_modes(self):
        g=Grid(7,4)
        for name in METHODS:
            s=Relax(g,name)
            for p in range(1,8):
                for q in range(1,8):
                    u=mode(7,p,q)
                    np.testing.assert_allclose(s.step(u),signed_symbol(g,name,p,q)*u,atol=3e-14)

    def test_mixed_nine_cli_data(self):
        with TemporaryDirectory() as directory:
            study(Path(directory),sizes=[9],limit=1)
            with (Path(directory)/"traces.csv").open() as f:
                rows=list(csv.DictReader(f))
            row=next(r for r in rows if r["case"]=="mesh-8" and
                     r["method"]=="point" and r["sweep"]=="1")
            gains=[1-(2/3)*(1-(np.cos(p*np.pi/10)+np.cos(q*np.pi/10)/64)/(1+1/64))
                   for p,q in ((1,1),(9,1),(1,9),(9,9),(2,6),(6,2))]
            self.assertAlmostEqual(float(row["error_ratio"]),np.sqrt(np.mean(np.square(gains))),places=14)
            self.assertEqual(int(row["arithmetic"]),810)

    def test_all_frequency_spectral_radius(self):
        # Infer T from a dense independent Kronecker A and explicit M inverse.
        # eigvals on the unsymmetrized iteration matrix is a separate algorithm.
        for g in (Grid(7,8),Grid(7,1,64,22.5),Grid(5,2,40,45)):
            A=dense_matrix(g)
            for method in METHODS:
                M=dense_block(A,g.n,method)
                T=np.eye(A.shape[0])-(2/3)*solve(M,A,assume_a="pos")
                vals=np.linalg.eigvals(T)
                measured=measure(g,method)
                self.assertLess(max(abs(vals.imag)),2e-13)
                self.assertAlmostEqual(measured["spectral_radius"],max(abs(vals)),places=12)
                self.assertAlmostEqual(measured["mu_min"],min(vals.real),places=12)
                self.assertAlmostEqual(measured["mu_max"],max(vals.real),places=12)
                self.assertLess(measured["replay_defect"],1e-11)

    def test_high_subspace_oracle(self):
        # Independent orthogonal high-pass projector from a multidimensional DST.
        g=Grid(7,1,64,45)
        n=g.n
        eye=np.eye(n*n).reshape(n*n,n,n)
        coefficients=dstn(eye,type=1,norm="ortho",axes=(-2,-1))
        coefficients[:,:(n-1)//2,:(n-1)//2]=0.
        projector=dstn(coefficients,type=1,norm="ortho",axes=(-2,-1)).reshape(n*n,n*n)
        A=dense_matrix(g)
        for method in METHODS:
            M=dense_block(A,n,method)
            T=np.eye(n*n)-(2/3)*solve(M,A,assume_a="pos")
            true_norm=svdvals(T@projector)[0]
            info,initial,after=analyze(Relax(g,method),high_basis(n))
            self.assertAlmostEqual(info["subspace_norm"],true_norm,places=13)
            self.assertAlmostEqual(info["replay_gain"],true_norm,places=13)
            np.testing.assert_allclose(projector@initial.ravel(),initial.ravel(),atol=1e-13)
            np.testing.assert_allclose(T@initial.ravel(),after.ravel(),atol=1e-13)

    def test_transpose(self):
        u=np.random.default_rng(11).normal(size=(9,9))
        for name,dual in zip(METHODS,("point","line-y","line-x")):
            x=Relax(Grid(9,1,32,17),name)
            y=Relax(Grid(9,1,32,73),dual)
            np.testing.assert_allclose(x.step(u).T,y.step(u.T),atol=2e-14)

    def test_polynomial_interior(self):
        # x*y gives -2*Kxy at all strictly interior stencil locations.
        g=Grid(7,3,32,22.5)
        y,x=np.indices((7,7))
        result=Relax(g,"point").apply(x*y*g.stretch)
        expected=-(g.contrast-1)*np.sin(2*np.deg2rad(g.angle))
        np.testing.assert_allclose(result[1:-1,1:-1],expected,atol=1e-11)

    def test_rotation_leaks(self):
        u=mode(15,1,15)
        for angle,minimum,maximum in ((0,-1,1e-12),(22.5,1e-4,1)):
            new=Relax(Grid(15,1,64,angle),"line-x").step(u)
            spill=np.linalg.norm(new-np.sum(u*new)*u)
            self.assertGreater(spill,minimum)
            self.assertLess(spill,maximum)


if __name__=="__main__":
    unittest.main(verbosity=2)
