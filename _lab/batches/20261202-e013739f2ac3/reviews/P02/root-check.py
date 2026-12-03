"""Independent scale-invariance and rank-exactness check."""
import numpy as np
from experiment import count_tails, design
y=np.arange(16.,dtype=float).reshape(1,8,2)
for scale in (1.,1e-16):
 observed,c,p=count_tails(scale*y,[0],design(8),design(16))
 print(f'scale {scale:g}, observed {float(observed[0]):g}, cluster tail {c[0]}, individual tail {p[0]}')
