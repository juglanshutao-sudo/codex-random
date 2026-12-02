# P04 independent reproduction and counterexamples

**Verdict: revise numerical admissibility for custom networks. H1 and H2 reproduce for the published networks.**

Batch 20261201-2cf221aeab, source fe17cb69b5f8c3859f72285c0071f2b7e3f31cdd. I used `git ls-tree` and `git show REV:path` to extract every project blob to a private temporary directory, and ran the commands there on Python 3.12.14. No author files were changed.

I read DESIGN.md, README.md, atlas.py and checks.py. Tested NumPy 2.3.5 and SciPy 1.17.0. `./verify.sh` exited 0, including all four saved scans (timing fields excluded), a CLI trace and analytic pair checks. The two-node conserved/overshooting forward step is exact, and the backward contrast at z=4 is 0.19999999999999998 against exp(-4)=0.01831563888873418.

**Open finding P04-R1 — an admitted reference loses a physically excited slow mode.** Save the following as stiff.json and run `python atlas.py trace stiff.json --step .5 --duration .5`.

```json
{"capacity":[1,1,1,1],"temperature":[1,1,0,0],"edges":[[0,1,1e15],[2,3,1e15],[0,2,1],[1,3,1]]}
```

Symmetry makes both strong-edge fluxes zero throughout. The contrast between pairs obeys dD/dt = -2D. At t=0.5 the exact temperatures are 0.6839397205857212 for the warm pair and 0.31606027941427883 for the cold pair. The forward step returns [0.5]*4 and its correct WRMS is exp(-1)/2 = 0.18393972 K. The CLI exits 0 and reports 0.1323996314 K. Its internal slow rate is 2.65733196 instead of 2, and its own reference at t=0 starts around [1.00754,1.00754,0.00777,0.00777]. Discarding the smallest eigenpair did not accurately separate the known constant mode. Even the implicit solution, which should be [.75,.75,.25,.25], reports component drift 0.1056 J on a closed 2 J initial system. The diagnostic does expose that drift, but uses an inaccurate reference for absolute error.

When the positive spectrum and stationary subspace cannot be resolved accurately, reject the network with an explanatory diagnostic, or strengthen the solver/reference and check a scale-sensitive numerical quality bound. Accept when the analytic symmetric case either returns its correct WRMS and implicit solution at the documented tolerance or reports unresolved numerics instead of a successful trace. Verify that the existing moderate-scale cases continue to reproduce.
