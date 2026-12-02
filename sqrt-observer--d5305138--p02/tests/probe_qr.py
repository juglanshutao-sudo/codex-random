"""Pre-implementation V0: joint Gram identities and singular process noise."""
import numpy as np
from scipy.linalg import solve_triangular

dtype = np.float32
L = np.array([[2, 0], [-1, 1]], dtype=dtype)
H = np.array([[1, 1], [1, 1.001]], dtype=dtype)
V = np.array([[.1, 0], [.03, .1]], dtype=dtype)
G = np.array([[0], [.2]], dtype=dtype)
prior = np.linalg.qr(np.column_stack([L, G]).T, mode='r').T
A = np.block([[V,H@prior], [np.zeros_like(V),prior]])
B = np.linalg.qr(A.T, mode='r').T
K = solve_triangular(B[:2,:2].T,B[2:,:2].T).T
P = (L@L.T + G@G.T).astype(float)
S = H@P@H.T + V.astype(float)@V.T
exact = np.linalg.solve(S,H@P).T
print('gain dtype',K.dtype,'max abs gain error',np.max(abs(exact-K)))
np.testing.assert_allclose(K,exact,rtol=.001,atol=1e-5)
