# Development and validation

| Stage | Goal and change | Actual execution | Remaining work |
|---|---|---|---|
| V0 | Establish independent two-body oracle, separate positivity and boundedness. Added standard-library probe. | `python3 probe.py` produced [V0 output](evidence/v0.json), conserved 1 J with a −0.25 K minimum. | Extend to components and full time courses. |
| V1 | Added user network parser, symmetric modal propagation, edge-flux forward and cached SPD backward solve, CSV trace and scan, four reproducible cases. | `./verify.sh` passed; it recomputed all 64 saved runs, compared the modal reference with SciPy dense expm and a scalar closed form, validated a partial last step, overflow, a stationary counterexample, and CLI success/error cases. [Measured convergence](evidence/checks.json). | Independent review; examine stiff-network limits and reference conditioning. |
