# Research record

Batch 20261201-af1d1e5384, P04. The project owner received confirmation of the shared registry commit cdfbd72 before beginning the implementation. We selected the problem to separate two contributions to error in piecewise integration, locating the material interface and allocating extra evaluations near it.

## Protocol locked before development

At 140 evaluations, aligned-adaptive must win strictly over uniform on at least 80% of 78 paired profiles and its median absolute error must be at least tenfold smaller. For p=0.25 and p=0.5 separately, the aligned-adaptive median must be at least twice as accurate as aligned-uniform. Failure of any condition rejects the combined claim. The 44, 76 and 268 evaluation budgets and ±1/1024, ±1/128 hint perturbations are secondary measurements. Keep exact ties and zeroes. A hint perturbation changes only the reported interface. All centers and powers are listed in the README.

## V0 · Core rule and evaluation accounting

Implemented open two-node quadrature, the proportional split, the cached two-half-panel policy and the callback counter. Tested all four methods on x³ with budgets 12, 20, 44, 76, 140 and 268 at hint 0.371. Each counter matched the specified budget. The largest cubic residual in the 24-method/budget combinations was 2.78e−17. The decision to initialize the unaligned adaptive control at the midpoint makes the costs of starting both adaptive arms identical.

## V1 · Fixed experiment and reproducibility

Added all four primary arms, exact-reference and shifted-hint experiments, controls, whole-budget traces and the CLI. Ran 1,248 primary rows, 624 sensitivity rows, 32 controls and one complete allocation trace. Compared analytic formula values against a 50-digit decimal oracle. All nine unit tests passed on CPython 3.12.14, including the end-to-end regeneration check. The observed 44-call crossover and nonmonotonic offset effect are reported alongside the primary endpoint. The first independent review is pending.
