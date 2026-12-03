# P04 V3 independent method check

**通过（已测辐射度模型、收费矩阵乘法比较、参考解与停止判定）。** Reviewer `/root/research_method`. Frozen V3 `ab57542e5c46076c82ec6915e7e44f77eccfc682`, V1 `4d3fffbdfbd83016a69ea8d0c1f94649fe524d7a`. Isolated tracked-blob snapshot, Linux, CPython 3.12.14, NumPy 2.3.5. I opened the frozen convergence PNG again. Common axes expose the earlier residual crossing and the later true-error crossing in the accelerated panel.

```sh
OPENBLAS_NUM_THREADS=1 python verify.py
python - <<'PY'
import json
open('original.json','w').write(json.dumps(dict(F=[[.5,.5],[.5,.5]],rho=[1-2**-53]*2,emission=[1,1])))
PY
python cavity.py run original.json --budget 2 --target 1e16 --out critical
python audit.py critical
python cavity.py spheres --area-ratio .375 > sphere.json
python cavity.py run sphere.json --out sphere
python audit.py sphere
```

For the original challenge, V1 returned 2^54 and missed an already-satisfied target. V3 gives the exact reference 2^53 at each patch. At zero initial state both the recorded error and contraction bound equal 9007199254740992, residual is 1 and both methods register first true hit at charged product 1. Auditing the four archived states passed. The source forms an exact rational operator for the supplied binary64 model; for larger systems a rational residual encloses the approximate reference and the output can distinguish an undecided target.

The new independent area ratio 3/8 gives outer radiosity 6a/(2+3a)=18/25 and inner radiosity 1+9/25=34/25, which matched the saved .72 and 1.36. With equal budgets of 80, ordinary and mixed first true hits were 31 and 4. Their first contraction-bound hits were 32 and 4. Standalone audit certified all 160 states. Project verification passed all 960 main states, 24 precision-challenge states, four reference sphere ratios, interval ambiguity, conservation and call accounting. Accelerated least-squares overhead is explicitly outside the transfer-count metric.

Unequal-area reciprocity now exercises the COMSOL concentric-sphere analytical benchmark. General geometry still needs external view factors and finite-memory safeguarded mixing does not inherit unrestricted Anderson/GMRES equivalence. Frozen plots and summaries only claim behaviour on the recorded models. V1 M1 is closed.
