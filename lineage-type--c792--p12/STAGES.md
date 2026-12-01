# Stage record

## V0 · Scope boundary probe

Goal: distinguish shared lambda parameters from let-polymorphic uses before implementing parsing or inference. Change: a finite model assigns Int and Bool to two uses under shared and independent choices. Check: the same pair of mixed requirements has one assignment under fresh instantiation and zero under capture. Same-type requirements have one shared assignment. The executable, transcript and SHA-256 manifest are in `evidence/v0_probe.py`, `v0-run.txt` and `V0.sha256`. Residual: the model tests only the chosen finite universe and does not derive principal types.

## V1 · Complete checker

Goal: accept a source file and print a principal type or a localized rejection. Change: implemented a lexer, parser, rank-one inference, products, a typed prelude, normalized printing and a CLI. Check: `evidence/v1-validation.txt` contains an actual run of the test suite and all four examples, including both failing commands' exit codes. The test suite checks ten hand-derived types, eight exact error spans, all nine combinations of three concrete argument types and 120 seeded terms with two different binders each. `evidence/v1-red.txt` records the initial missing-module failure. `evidence/V1.sha256` freezes the implementation, tests, examples and docs for independent review.

Residual: diagnostics identify the point at which the two types meet. A reviewer can assess whether a second location connecting the earlier use of a captured variable to the final conflict would make the source easier to repair. The recursive implementation targets small reproductions.
