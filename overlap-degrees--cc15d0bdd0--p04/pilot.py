"""V0 risk experiment. SciPy's Welch estimator is the baseline."""
import numpy as np
from scipy.signal import welch, windows
from scipy.stats import chi2

window = windows.hann(128, sym=False)
hop, records, length = 32, 512, 1024
segments = 1 + (length - len(window)) // hop
penalty = 1.
for j in range(1, (len(window) - 1) // hop + 1):
    lag = j * hop
    overlap = (window[lag:] @ window[:-lag]) / (window @ window)
    penalty += 2 * (1 - j / segments) * overlap**2
x = np.random.default_rng(817).normal(size=(records, length))
_, psd = welch(x, fs=128, window=window, nperseg=128, noverlap=96, detrend=False)
print(f"pilot seed=817 records={records} N=1024 L=128 k=19 expected_PSD={2/128:g} K={segments}")
for mode, dof in [('independent', 2*segments), ('overlap', 2*segments/penalty)]:
    pivot = dof * psd[:, 19] / (2/128)
    hits = ((chi2.ppf(.025, dof) <= pivot) & (pivot <= chi2.ppf(.975, dof))).sum()
    print(f"{mode}: dof={dof:.5f} hits={hits}/{records} coverage={hits/records:.5f}")
