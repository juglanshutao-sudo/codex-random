"""Independent dense finite differences and block solves on small grids."""
import unittest
import numpy as np
from scipy.linalg import solve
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
