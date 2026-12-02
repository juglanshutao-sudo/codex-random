# Actual iteration record

## V0 — completion semantics core, complete

Goal: falsify mishandled unresolved calls, equality-boundary real time, CAS results
or atomic key partitioning before building the product. Wrote design and six
known-answer tests first. The first run failed with missing `history_witness` module
(`artifacts/v0-red.txt`). Implemented strict parser, four specifications, iterative
search/cache, footprint components and independent built-in replay. All six probes
passed (`artifacts/v0-green.txt`). No core semantic requirement was relaxed.

Remaining: complete CLI/recorder/reducer/render, independent oracle and actual
persistent outputs; V0 was not presented as a product.

## V1 — standalone workflow, complete pending independent review

Added package/CLI, isolated search/replay process, strict budgets, atomic output,
input/output collision protection, no-certificate tombstones for failed new runs,
plugin opt-in and example, real threaded recorders for CAS/queue/set, formal
1-minimal reducer, diagnostic rejection samples, accessible SVG and inspected PNGs.
Added independent all-permutations oracle, three search-mode agreement checks,
malformed/tampered/blocked-plugin tests, original examples and reproducible demo /
benchmark scripts. View-based SVG correction made pending dashes and info events
legible and distinguished completed versus dropped unresolved operations.

Actual evidence: 31 unittest methods pass in retained log; 188 distinct test
histories × three search modes, including sixteen eight-operation histories;
28 actual CLI commands have expected exit codes; all saved success witnesses
reopen/replay. Local eight-operation repeated-write benchmark reduces 13,700 nodes
to 128 with memoization; legal keyed components reduce the other case to 8.
Raw peak-memory/time numbers include the cache memory tradeoff.

Observed issue retained: unconstrained formal deletion can reduce a lost-update
trace to an orphan snapshot. The V1 reducer's contract and report say formal
failing subhistory, not re-executable or causal failure reproduction. This specific
outcome motivates the V3 proposal below; it is not hidden as a successful race
minimization. No claim of independent approval, distributed-system verification,
external-tool benchmark or browser capture is made.

## V2 — historical pending state at the V1 freeze

No findings received and no independent approval claimed. Owner remains responsible
for implementing valid findings and supplying concrete fix/recheck evidence. Root
will manage immutable source targets and independent rechecks.

## V3 — historical proposal recorded at the V1 freeze

Priority 1: dependency-aware failure reduction. Add explicit deletion dependencies
(or a conservative model-supplied dependency relation), validate them, delete
transitive dependency closures, retain causal support for observed values and
compare against the observed orphan-snapshot result. Report dependency-closed
1-minimality distinctly from arbitrary one-operation deletion minimality. Recheck
real-time invariants and independent oracle classification; avoid claiming inferred
read-from edges are uniquely known when concurrent writes are ambiguous.

Priority 2: replace quadratic precedence construction with an event-frontier
representation for longer sequential traces. Benchmark on increasing linear and
mixed-overlap histories; preserve exact equal-event ordering, pending intervals
and global component witness merge. Implement only after independent review or
measurements confirm its value; no version-number-only iteration is planned.


## V2 — capture boundary correction implemented; independent recheck pending

Actual independent review `/root/review_systems` returned changes_required with
Important P12-SYS-001. Read its full report and original mutation probe; kept all
reviewer files and old failure evidence unchanged. New regressions first reproduced
six failures, and the unmodified independent probe separately reproduced the original
legal→illegal verdict flip before production changes.

Changed `history.snapshot_json` and Recorder construction/event/history boundaries:
strict JSON value copies at event time, private event storage, lock-protected detached
snapshots, preserving actual function-call ordering and return identity. Invalid
response JSON now records unknown effect plus a capture exception. Six new regression
methods pass; the unchanged independent probe now writes stable before/after records
and hashes and legal results, then fails its final *old-defect* assertion as expected.
Detailed explanation and author assertions are retained in `artifacts/v2/`.

This is an implemented correction, not a self-closed review finding. Same-reviewer
independent recheck of a new immutable source target remains pending.

## V3 — declared dependency closure reduction implemented

Implemented the previous concrete proposal, keeping the original formal mode.
Added exact history-bound declarations, ID/relation validation, transitive dependent
closure, cycle groups, deterministic root-cluster trials, projected dependency export,
distinct local minimality labels and `verify-reduction` to reconstruct and rerun every
advertised final trial. Incorrect/tampered declarations and false minimality claims
are errors; undecided trials cannot justify deletion or completion. A final success
at an exactly exhausted check cap is correctly recognized as completed evidence.

Actual before/after: the preserved V1 real set race reduces formally to one orphan
snapshot. An explicit investigator declaration that the snapshot requires both adds
produces a three-operation closed local minimum; all three deletion closures pass.
15 new CLI commands persist/reopen/reverify/repeat results, including invalid inputs,
unknown/incomplete budgets and report tampering. Independent truth-table closure
enumeration covers all 64 directed graphs on three IDs, 224 closed subsets and 336
root deletions; a separate permutation oracle verifies every possible subhistory and
all final minimality trials. Raw matrix is retained, not only summary counts.

Full current suite: 47 methods pass in 5.073s. The version 1.1.0 wheel installs offline
into an isolated temporary target; capture mutation regression, check/replay and
minimize/verify-reduction run outside the source cwd. All 12 packaged source files
match current source bytes. Two new formal/closed comparison SVG rasterizations were
actually opened; they are rendered images, not browser screenshots.

Remaining scope is explicit: constraints are supplied retention rules, not proven
causal dependencies; returned histories are detached caller-owned JSON, not immutable
objects; no global minimum or unique read-from inference; exponential search and
cooperative direct-API plugin limits remain. A bounded 4^4 fully overlapping binary
register exploration found no local/global-minimum counterexample in that family;
that negative probe is retained and is not used to strengthen the local claim.
Independent V2/V3 recheck remains pending. No approval or source/remote SHA is invented.
