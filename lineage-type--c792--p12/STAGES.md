# Stage record

## V0 · Scope boundary probe

Goal: distinguish shared lambda parameters from let-polymorphic uses before implementing parsing or inference. Change: a finite model assigns Int and Bool to two uses under shared and independent choices. Check: the same pair of mixed requirements has one assignment under fresh instantiation and zero under capture. Same-type requirements have one shared assignment. The executable, transcript and SHA-256 manifest are in `evidence/v0_probe.py`, `v0-run.txt` and `V0.sha256`. Residual: the model tests only the chosen finite universe and does not derive principal types.

## V1 · Complete checker

Goal: accept a source file and print a principal type or a localized rejection. Change: implemented a lexer, parser, rank-one inference, products, a typed prelude, normalized printing and a CLI. Check: `evidence/v1-validation.txt` contains an actual run of the test suite and all four examples, including both failing commands' exit codes. The test suite checks ten hand-derived types, eight exact error spans, all nine combinations of three concrete argument types and 120 seeded terms with two different binders each. `evidence/v1-red.txt` records the initial missing-module failure. `evidence/V1.sha256` freezes the implementation, tests, examples and docs for independent review.

Residual: diagnostics identify the point at which the two types meet. A reviewer can assess whether a second location connecting the earlier use of a captured variable to the final conflict would make the source easier to repair. The recursive implementation targets small reproductions.

## V2 · Distinguish the failing phase

Goal: address independent review R1. The original catch around the entire check rewrote a type-printer overflow to a generic error at offset zero. Change: retain the final expression's span for a successful inference whose type is too large to print. Parser and inference nesting now have separate codes. Oversized types in diagnostic messages are abbreviated while preserving the original error and span. Check: all eight test groups passed, including the reviewer's 14-level expansion, that expansion in an incompatible application, and deep parser nesting. See `evidence/v2-red.txt` and `evidence/v2-validation.txt`. Residual: inference depth diagnostics identify the whole expression.

## V3 · Trace the earlier constraint

Goal: show where an incompatible type was established. Change: each unification link can carry a source origin. Path compression retains the representative's evidence; scheme freshening copies origin-bearing links while keeping captured variables shared. The CLI can report a previous argument or declaration, an earlier use as a function, or the conditional's other branch. Fixed application spans to include a grouped argument's closing delimiter when marking the entire callee.

Check: all 16 test groups passed. Eight V3 cases exercise the earlier and current sources through aliases, partially generalized functions, independent calls, non-callable values, branch disagreement, large error displays and ordinary ground types. The two R1 extensions from independent reviewer P13 retain `type-mismatch` and `not-callable` on line 17. The new multi-line example explains the conflict on line 5 using the Boolean on line 4. See `evidence/v3-red.txt`, `evidence/v3-validation.txt` and `evidence/V3.sha256`. Residual: related locations explain the constraints retained by this traversal. The checker does not compute a globally minimal conflict set.

### Replay frozen versions

V1 is archived as `evidence/v1-source.tar.gz` (SHA-256 `318abbc6f7e06feb493b54262908fc05b9802e060c5c7af9d3721d10da19affc`). Extract it into an empty directory and run `sha256sum -c evidence/V1.sha256` there. For V2, extract V1 and then `evidence/v2-source.tar.gz` into the same directory. Verify with `sha256sum -c evidence/V2.sha256`. The V2 overlay SHA-256 is `5142c374c5f59215e22edb70fec92cfa876f04a57ed2c0e8e36adbe0d0992ef7`. Verify the current checkout with `sha256sum -c evidence/V3.sha256`.
