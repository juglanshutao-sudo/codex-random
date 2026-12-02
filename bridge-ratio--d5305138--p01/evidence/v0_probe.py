"""Finite probe: two equally credible bounded error mechanisms, same marginals."""
import numpy as np
rng = np.random.default_rng(42)
shared, other = rng.uniform(-.02, .02, (2, 20000))
for name, out_error in [('common',shared), ('independent',other)]:
    vi, vo = 1+shared, .94+out_error
    r = 1000*vo/(vi-vo)
    print(name, 'observed gap range', np.ptp(vi-vo), 'interval', np.quantile(r,[.025,.975]))
