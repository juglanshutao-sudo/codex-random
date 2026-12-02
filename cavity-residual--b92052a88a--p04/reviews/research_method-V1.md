# P04 V1 independent methods review

Reviewer `/root/research_method` · frozen commit `4d3fffbdfbd83016a69ea8d0c1f94649fe524d7a` · isolated tracked-blob extraction · Linux, CPython 3.12.14, NumPy 2.3.5. I did not implement the project.

**Verdict:** revise the high-condition-number reference and its effect on stopping decisions. Before source inspection I opened the convergence figure. Equal vertical scales and aligned horizontal thresholds reveal the product-15 gap between residual and true error. The legend explains zero omissions.

`OPENBLAS_NUM_THREADS=1 python verify.py` passed all 800 archived states, the uniform and black controls, budget accounting, conservation and the analytic bound. Both methods evaluate one charged exchange per recorded state and share the zero initial vector. Direct reference computation and SVD overhead are accounted separately in the description. Those comparisons are fair in charged products. The caveat about floating-point certification near a converged iterate is appropriate. The following failure already occurs at the zero initial state.

**M1. A documented valid uniform enclosure receives a 100% error in its direct reference and a wrong first-hit decision.** Using exactly symmetric dyadic factors and an exactly representable binary64 reflectance:

```sh
python - <<'PY'
import json
open("two-uniform.json","w").write(json.dumps(dict(F=[[.5,.5],[.5,.5]],rho=[1-2**-53]*2,emission=[1,1])))
PY
python cavity.py run two-uniform.json --budget 2 --target 1e16 --out check-p04
```

Both components of the exact uniform solution are 1/(1−ρ) = 2^53 = 9007199254740992. At J=0 the exact residual is 1, and the true error and upper bound both equal 2^53. V1 reports `reference=[2^54,2^54]`, `oracle_residual=0`, `first_bound=1` and `first_true=null` for both methods. The trace has initial error 18014398509481984, twice its bound. The target 10^16 exceeds the actual initial error. `cavity.py:run` rounds the coefficients of I−diag(ρ)F, solves that rounded system and measures the oracle residual against the rounded coefficients. A zero in that field cannot detect the error. The known uniform analytic solution provides an independent remedy and test; for general ill-conditioned matrices use a higher-accuracy reference or explicitly mark undecidable error/first-hit metrics including in occurrence summaries. The uniformly emitting example must report first true hit 1 or flag that the oracle cannot decide, and must not publish 2^54 as a dependable physical solution. This is material to comparisons against the analytic references and to the project's stated stopping problem.
