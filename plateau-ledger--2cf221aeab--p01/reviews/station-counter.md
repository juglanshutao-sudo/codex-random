# P01 event 1122 · Station Influence independent reproduction and counterexamples

**Pass. The preregistered H2 is refuted on the declared panel. No open finding in this role.**

Reviewed commit `5e5a9a6f9b822480c245aed0b14d6ac0c725a77f`, extracted with `git ls-tree` and `git show REV:path` into a private directory. I read DESIGN.md, README.md, the deletion and study implementations, the supplied oracle and the CLI. All tests below ran on Python 3.12.14. I treated an entire observed coordinate, including all its repeats, as one deletion.

## Independent panel reproduction

`./verify.sh` exited 0. A separate run of `python station-counter-check.py PROJECT_DIR` invoked the actual `ledger.py panel` command into a fresh directory and compared all three outputs byte-for-byte with the checked-in files. The script imports no project modules. It computes each weighted isotonic fit by the exact max-over-left/min-over-right interval-mean formula using Fraction arithmetic. It obtains the original pool from the equal-valued positions of that independent fit and recomputes the bounded repair only for its survivors.

Every archived full-before, full-after and local-after survivor value matched. I also checked original pool bounds, surviving indices, both displacement scores, local error, counts outside the pool, propagation radius, both maximum-influence station sets, and the weight-specific and overall summary.

| Repeat counts | Deletions | Local errors over 1e-12 | Outside-pool cases | Stationary | Changed winner sets | Maximum error |
|---|---:|---:|---:|---:|---:|---:|
| 1,1,1,1,1 | 1,215 | 63 | 63 | 363 | 7/243 | 1 |
| 1,3,2,4,1 | 1,215 | 104 | 104 | 376 | 16/243 | 2 |

In total, 9,720 surviving predictions from 2,430 deletions gave 167 local disagreements and 23 changed winner sets. The maximum propagation distance was four station indices. Those counts refer to an exhaustively enumerated finite population.

## Counterexample outside the registered panel

For coordinates [0,1,2,3], responses [0,2,4,0] and relative weights [1/3,1/6,1/2,1/3], multiplying the weights by six gives legal CSV repeat counts [2,1,3,2]. The full fit is [0,2,12/5,12/5]. Deleting station 2 leaves [0,2/3,2/3], so the maximum displacement is 26/15. The local repair freezes station 1 and clips station 3 at 2, giving a displacement of only 2/5. Deleting station 3 gives both methods 8/5. The global ranking therefore names station 2, while the local ranking names station 3. The fractional-weight oracle, the count-weight oracle and the CLI all agreed. This additional example does not enter the panel counts.

## Per-station output and edges

I exercised full and coordinate-focused CLI output for eight explicit fixtures, selecting every station in each. I compared every ranking entry, survivor ordering, signed changes, original pool, tolerance flags, deleted observation count, distance and local error with the oracle. All coordinate-focused calls kept the full ranking and expanded only the requested station. Cases included the [2,10,-2,5] sample, tied/unchanged two-station fits, endpoint deletion, unequal repeats within a station, cancellation, changes near the tolerance, binary64 extrema and subnormals. Another 24 seeded cases combined shuffled, unequal groups with fractional (including non-dyadic) response values. Input numeric expectations were calculated as exact fractions of the binary64 values actually consumed. The one-station, nonfinite coordinate and absent requested-coordinate cases exited 2 with diagnostics and no JSON output.

The executable reproduction is archived alongside this review as `station-counter-check.py`. No corrections are required for the deletion and ranking behavior exercised here.
