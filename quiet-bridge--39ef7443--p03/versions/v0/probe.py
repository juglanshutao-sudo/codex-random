"""Independent loop-based support and reconstruction probe."""
import json
import numpy as np

N, W, H = 1024, 128, 32
window = np.hanning(W)
rng = np.random.default_rng(20261202)
results = []
for gap in [192, 32]:
    x = rng.normal(size=N)
    x[N//2-gap//2:N//2+gap//2] = 0
    y = x.copy()
    y[N//2:] *= -1
    def frames(z):
        z = np.pad(z, W)
        return np.array([np.fft.rfft(z[i:i+W]*window)
                         for i in range(0, len(z)-W+1, H)])
    a, b = frames(x), frames(y)
    recon = np.zeros(N+2*W)
    weights = np.zeros_like(recon)
    for j, row in enumerate(a):
        section = slice(j*H,j*H+W)
        recon[section] += window*np.fft.irfft(row)
        weights[section] += window**2
    err = np.max(abs(recon[W:-W]/weights[W:-W]-x))
    results.append(dict(gap=gap, max_mag_diff=float(abs(abs(a)-abs(b)).max()),
                        max_synthesis_error=float(err)))
print(json.dumps(results, indent=2))
assert results[0]['max_mag_diff'] <= 1e-12
assert results[1]['max_mag_diff'] > 1e-5
assert max(r['max_synthesis_error'] for r in results) <= 1e-12
