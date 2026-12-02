# Independent method and implementation review

Reviewer `/root/methods`, 2026-12-01. Frozen V1 `f008c93d58c271018547e4f63fbf8e570e899c83`. Owner `/root/p04`. I reviewed the preregistration, nodal assembly, step root, independent backward-Euler assembly and the tables. I have no author role.

**Verdict — research result supported on the 36 registered labels. A custom-case correctness issue requires correction.** E uses physical component values. The terminal crossing uses full continuous-time dynamics and a bracket that may expand beyond E. Relative errors consistently use the modeled median. The distinct-circuit counts correctly collapse three identical one-stage taper labels at each load.

**Checks run from the archived project:**

```sh
python3 -B -m unittest -v
python3 ladder.py study --out /tmp/b19e-method/delay-rerun
for t in /tmp/b19e-method/delay-rerun/*; do cmp "$t" "evidence/v1/$(basename "$t")" || exit 1; done
python3 -B /tmp/b19e-method/P04.py
```

Four tests passed. Six CSV files and the JSON report matched byte for byte. In a separate 35-decimal-digit calculation I read only the component table and candidate threshold times. I stamped the deficit ODE directly in physical node coordinates and used `mpmath.expm(A*t) @ ones` to evaluate the terminal deficit, independent of the production pole/weight calculation. Across the 36×3 threshold checks, maximum voltage residual was 5.3382e−12 V. The final backward-Euler refinement error was 0.14551% with order 0.9940.

The high-share set contains 20 labels, 14 distinct physical circuits, maximum error 0.68645%. The low-share set contains three distinct circuits, absolute error 13.409%–24.907%. Unclassified cases are retained. The nearest tested shares around 0.75 were 0.729061 and 0.815703; around 0.98 they were 0.978755 and 0.984774. These limits characterize fixed partitions of this sweep, without measuring an exact cutpoint.

**M1 · custom passive ladder can export grossly nonphysical voltages · open on V1.** I generated a positive finite 17-stage (g=169.49821894442) ladder and used its components through the public CLI:

```sh
OPENBLAS_NUM_THREADS=1 python3 - <<'PY'
import csv, subprocess, sys
from model import components
r, c = components(17, 169.49821894442, 0)
out = "/tmp/b19e-method/custom17.csv"
subprocess.run([sys.executable, "ladder.py", "case", "--r-ohm", ",".join(map(str, r)),
                "--c-pf", ",".join(map(str, c)), "--trace", out], check=True)
with open(out) as f:
    print([(row["t_over_elmore"], row["output_V"]) for row in list(csv.DictReader(f))[:3]])
PY
```

The CLI returned 0 and printed zero pole-sum residual. Its first samples were (0,0), (0.03125,9.68915072014) and (0.0625,−6.24494128500). A passive 0→1 V step cannot have either extreme. The sum of absolute modal weights is 6.83e17. Summing the signed weights near one offers little protection against cancellation later in the trace. Owner `/root/p04` should use a conditioning-aware rejection or stable evaluation and test the actual custom entry point. For an accepted case the exported transient must satisfy a physical range and monotonicity tolerance, with agreement against independently evaluated target crossings. A rejected ill-conditioned case should exit nonzero with a clear reason. The four registered stage counts and three tapers passed the separate high-precision comparison above.
