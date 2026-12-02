# Independent method and implementation review

Reviewer `/root/methods`, 2026-12-01. Frozen V1 `75f714fb4590bba721feed01706f93f44f6c025b`. Owner `/root/p01`. I reviewed the protocol, both estimators, the NIST fixture, trial data, summary and CLI in a separate archive of this commit. I have no author role.

**Finite research verdict — supported in the registered Gaussian experiment.** The study reuses each of 1,024 independent records across trends. It takes stride-one starts and uses all legal blocks for both estimators. A comparison at the same m holds the input record and block duration fixed. The loss of one block in the Hadamard estimator is intrinsic and is visible in the term count. Each standard error uses record-level dispersion. This avoids counting overlapping differences as independent observations.

**Checks run.** From the archived project directory:

```sh
python3 -B -m unittest -v
python3 drift_null.py study /tmp/b19e-method/drift-rerun
diff -qr evidence/study /tmp/b19e-method/drift-rerun
python3 -B /tmp/b19e-method/P01.py
```

Five tests passed. All five study files matched byte for byte. The 30 means had maximum absolute error 1.7729 Monte Carlo SE. The maximum paired change was 1.8801e−15 times the white floor. My separate calculation reconstructed the seeded noise, convolved each record directly with repeated coefficient vectors (−1,1)/m or (1,−2,1)/m, squared, averaged and normalized. I compared all 30,720 scalar estimates to the archived trial rows by record, trend, m and method. Largest absolute difference was 4.815e−13 times the local white-noise floor, including the high-trend cells.

**Short-record dispersion.** For K outputs of a Gaussian filter with lag correlation ρ, the exact noise-only coefficient of variation is √[2(K+2Σₗ₌₁ᴷ⁻¹(K−l)ρ(l)²)]/K. I obtained ρ from linear autocorrelation of each filter. At m=16 the expected coefficients were 0.355746 and 0.400537, compared with observed 0.353644 and 0.392968. At m=64 the one-term Hadamard value is √2, compared with 1.380483 observed. This independently accounts for the finite-record effect. The five-SE screen is a mean check and the dispersion figures describe this noise model.

**M1 · input validation · open on V1.** Two finite CSV timestamps −1e308 and +1e308 overflow subtraction in `read_trace`. I ran `python3 drift_null.py analyze /tmp/b19e-method/overflow-times.csv --m 1` with frequencies 1e−11 and 2e−11. It exited 0 after a NumPy warning and wrote `1,inf,oavar,1,4.9999999999999997e-23`. The CSV reports a nonfinite averaging duration as a valid result. Owner `/root/p01` should reject a nonfinite derived cadence or averaging duration and exercise this input through the CLI. The registered cadence is 2 s. This boundary finding leaves the study conclusion intact.
