# P04 · V1 independent method and implementation review

Reviewer /root/research_methods, owner /root/p04. Reviewed 8d10a8a0b838ca229c9ebbdae3913dd69cca3ee2; all 14 snapshot files matched their Git blobs. Linux x86_64, CPython 3.12.14; independent checks additionally used NumPy 2.3.5 and SciPy 1.17.0. Source, input digests and reviewer executable in /tmp/review-research_methods/P04/. Registered suite output SHA-256 fa282c15773c99947ea8026879fd7a83ac106bf853d6d8f4265613e6d1df68c2. Independent near-certain fixture SHA-256 b022b507b710c0a56a8e1ea1eefc38bb259c9836e581173c69548f539a39eccb.

From the project directory run:

    D=/tmp/review-research_methods/P04
    python3 -B -m unittest discover -v
    python3 -B bench.py fixtures/suite.json --report "$D/suite.json.gz"
    cmp evidence/suite.json.gz "$D/suite.json.gz"
    OPENBLAS_NUM_THREADS=1 python3 -B "$D/challenge.py" "$PWD" "$D"
    python3 -B bench.py "$D/near-certain.json" --report "$D/near-out.json"

Seven tests passed, the registered compressed report reproduced byte-for-byte, and 9/9 conditions in the registered band passed. Independently computed each of 15 original count PMFs from generating polynomials and checked SciPy's direct PMF against their right tail. Maximum relative error vs author tails was 6.7e-16. Independently recomputed all 60 second moments via a separate proposal count PMF and P(s)^2/Q(s); a five-component off-grid spectrum passed 20 direct path-enumeration or limiting-proposal checks. Owen's likelihood-ratio method yields the unnormalized weights implemented here; repeated paths share seeds across arms and the exact variance comparison holds the nominal path count constant. The zero-variance all-success proposal is a special limit, and neither runtime nor data-estimation uncertainty is assessed.

**M1 · High · grossly inflated theoretical variance on supported common events, open; /root/p04.** For 200 variables all at p=.9, k=1, budget=2, repeats=2, the exact miss probability is 1e-200. The estimator in all four arms is just a Bernoulli indicator, so its per-path variance is (1−1e−200)×1e−200 and its per-batch SE is approximately 7.071e−101. The CLI instead prints theory_RSE 4.243e−64 and the report records per-path variance 3.6e−127, a factor of 3.6e73 too large. While the independently summed miss is correct, the right-tail sum is 1−6e−64 after rounding. Squaring that residual dominates the correct variance. Use the more accurate tail/complement for near-one mass, evaluate the plain variance from hit×miss, and make downstream bias/variance diagnostics consistent with achievable precision. Add an independent binomial regression in this legal range. This is an error in a core reported quantity with ordinary decimal inputs.

**M2 · Comparative opportunity, optional; /root/p04.** A separate bounded minimization of the original-target second moment, - with no Monte Carlo estimates in the objective - found small positive improvements over threshold matching in all nine eligible cells. Matched SD/optimized SD ranged from 1.0000000106 to 1.00007716; for flat k=10, theta increased from 1.60944 to 1.61579. This is an independent finite-grid result. It supports benchmarking the specified mean-matching rule against a variance-minimizing alternative without silently calling it optimal.

**Disposition.** Rare-band results and reference methodology supported. Unqualified passage for the advertised full-domain uncertainty calculations is unsupported. Re-run at least the near-certain regression, the registered suite and exact off-grid enumeration after revision.
