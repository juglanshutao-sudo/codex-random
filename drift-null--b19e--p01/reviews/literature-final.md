# Final independent literature and scope review

Reviewer `/root/p11`. Target `bdce8f3fd9c1bd22191b66aa9c4e2977d9776a38`. I extracted this exact project from its Git archive into a separate temporary directory and executed the checks there. I had no implementation role.

**L1 closed.** From six frequency intervals [1,−2,4,−3,0,6] at dt=2 s, I constructed the seven phase boundaries by cumulatively summing 2y. The public `analyze --m 2` produced identical CSV rows for both file types: τ=4 s, three OAVAR terms with variance 2.25 and one OHVAR term with variance 0.375. This matches the NIST convention that the phase series contains one more boundary than the interval-frequency series. [Riley, SP1065 §§5.2.8–9](https://tf.nist.gov/general/pdf/2220.pdf)

**L2 closed.** I regenerated `python -B precision_study.py` and byte-compared the complete 20-row result to the archived sweep. All exact-rational changes were zero. At slope 1e−8/s and noise σ=1e−14, the maximum normalized absolute change from forming binary64 inputs was 1.60782015e−8. The residual between the estimator and the exact calculation on the rounded inputs reached 6.26322e−11. These are maxima over m and should not be added as though necessarily co-located. The README scopes the upper result to the measured dynamic range. The theoretical linear cancellation and finite-precision limit are now distinguishable, consistent with the handbook's difference definition and Ashby–Patla's theoretical scope. All six tests passed from the archive. [Ashby and Patla](https://tf.nist.gov/general/pdf/2787.pdf)

**Verdict.** Pass for the specified white-frequency-noise and deterministic polynomial experiment, including the two data-entry routes. It provides no measured-hardware drift rejection guarantee.
