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

## V2 — pending independent review

No findings received and no independent approval claimed. Owner remains responsible
for implementing valid findings and supplying concrete fix/recheck evidence. Root
will manage immutable source targets and independent rechecks.

## V3 — proposed substantive deepening, not implemented or counted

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
