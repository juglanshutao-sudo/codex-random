# P04 · Independent research reproduction, raw evidence and numerical boundaries · gamma

**Verdict: findings to resolve.** The registered raw evidence supports the fixed-cloud result and the inconclusive tracking comparison. Valid deterministic offsets violate both uniform-weight identity and the exact-temperature fixture outside the archived random draws.

Reviewed 2026-12-01 on Linux x86_64, CPython 3.12.14 and NumPy 2.3.5 using a clean archive of `342aaea6b1f7657dcc4d50d043e001e3a237d301:particle-order--fadabdc2--p04` excluding docs/reviews. I inspected the preregistration, implementations of the three resamplers, seed allocation, propagation and missing-observation logic, bootstrap and audit. SHA-256 of evidence/contrasts.csv is `fc2939ede3c3e38b6d2490c112abac029f231e7953779c19fa43d09c8af3b3b8`.

## Registered study

I ran `python3 -B spike.py` and `python3 -B verify.py`. All four tests passed, including clean numerical evidence regeneration. The spike returned [21,23] °C for alternating and [22,22] °C for sorted particles at offsets .25 and .75. I independently checked 55,296 archived fixture outcomes and found systematic alternating/sorted MSE 1/0 at each of the three budgets. For the tracking study I constructed a lower-triangular impulse-response matrix from prior and process noise, formed its covariance and performed direct Gaussian conditioning on every available observation history in all 144 simulated trajectories. Across 6,912 path/time values, maximum discrepancies were 7.11e−15 °C for posterior means and 6.04e−16 °C² for variances, including every dropout. From raw step estimates and reference means I reconstructed the precise, N=16 primary RMSEs as 0.14300025 and 0.14891813 °C. Paired trajectory differences gave −0.00172754 °C² and a 2,000-path-resample interval [−0.00406360, +0.00050878] °C². Sharing common innovations across methods supports pairing within a budget. These synthetic paths supply no estimate of an actual building’s temperature.

## Medium · Floating-point CDF boundaries violate known resampler identities

Run this minimal probe in the project directory:

```python
import numpy as np
from resampling import ancestor_indices
u = np.full(4, np.nextafter(1., 0.))
for method in ('stratified', 'systematic'):
    print(ancestor_indices(np.ones(4), u, method))
x = np.repeat([19., 23.], 128)
weights = np.where(x == 19, .5, 1.5) / 256
print(x[ancestor_indices(weights, np.zeros(256), 'systematic')].mean())
```

Both uniform-weight rows return [0,2,3,3]. Each stratum corresponds to exactly one particle, so each must return [0,1,2,3]. The upper offset lies in the API's legal [0,1) range and can occur with the documented generator. The exact sorted fixture at a **zero** offset returns 21.984375 °C for N=256, whereas the represented weights are exactly dyadic, the cool mass is exactly 1/4 and the correct result is 22 °C. At N=16 and the predecessor-of-one offset the sorted fixture returns 22.25 °C. Arithmetic in (stratum + offset)/N can round up to interior endpoints, and scaling by the maximum before accumulating the CDF introduces small changes to exact representable cutoff locations. Clipping only against 1.0 leaves the internal boundaries vulnerable. Preserve half-open stratum and CDF semantics at representable boundaries, avoid needless loss of exact dyadic mass in normal-size inputs, and add regression tests for both examples. The archived empirical MSE and the ideal mathematical fixture identity remain distinguishable.

## Source comparisons

Douc, Cappé and Moulines give the interleaved two-value counterexample; the experiment sets its temperatures and weights. Gerber, Chopin and Whiteley study order-sensitive resampling and convergence; 48 synthetic trajectories here do not establish an asymptotic rate. Kalman’s model gives a reference in this linear-Gaussian case. I checked all three sources; the publisher’s DOI rejected direct access, so I used a university-hosted copy of the original Kalman paper. [Douc et al.](https://arxiv.org/html/cs/0507025v1) · [Gerber et al.](https://arxiv.org/abs/1707.01845) · [Kalman](https://cs-www.cs.yale.edu/homes/yry/readings/general/Kalman1960.pdf)
