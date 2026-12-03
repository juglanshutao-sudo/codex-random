"""Minimal falsification experiment, independent of the production code."""
import math
import numpy as np

q_means, p_means = [], []
a = math.exp(-1)
for child in np.random.SeedSequence(42004).spawn(24):
    rng = np.random.default_rng(child)
    q = p = sum_q = sum_p = 0.0
    for i, normal in enumerate(rng.standard_normal(512 + 8192)):
        p -= q / 2
        q += p / 2
        p = a * p + math.sqrt(1 - a * a) * normal
        q += p / 2
        p -= q / 2
        if i >= 512:
            sum_q += q * q
            sum_p += p * p
    q_means.append(sum_q / 8192)
    p_means.append(sum_p / 8192)
print('replicate,q2,p2')
for i, (q2, p2) in enumerate(zip(q_means, p_means)):
    print(f'{i},{q2:.10f},{p2:.10f}')
qbar, pbar = np.mean(q_means), np.mean(p_means)
# At h=2, the centered map in (q,p) has diagonal entries (-a,-1)
# in BAOAB order and a zero lower-left entry.
c = math.exp(-2)
half_kick = np.array([[1, 0], [-1, 1]])
half_drift = np.array([[1, 1], [0, 1]])
m = half_kick @ half_drift @ np.diag([1, c]) @ half_drift @ half_kick
rho = max(abs(np.linalg.eigvals(m)))
print(f'mean q2={qbar:.8f} p2={pbar:.8f} boundary_rho={rho:.8f}')
assert .96 <= qbar <= 1.04 and .72 <= pbar <= .78 and abs(rho - 1) < 1e-12
