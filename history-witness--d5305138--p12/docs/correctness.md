# Correctness scope and audit guide

## Search argument

Let R be all completed `ok`/`fail` operations, U unresolved operations. A valid
completion selects some U' ⊆ U and supplies legal successful results, then orders
R ∪ U' consistently with recorded response-before-invocation edges. This is exactly
the finite completion/deletion convention read in Herlihy–Wing §2.2, with `info`
treated as an unresolved call and explicit guaranteed-no-effect failures added as
completed no-ops.

At a node, the selected-operation bitset and exact state represent a legal prefix.
Every unselected operation whose required predecessors have been selected is tried;
all finite model alternatives are tried. An `ok` is accepted only on exact result
match. A pending operation may be tried before any later observed read that needs
it. Once all R are selected, remaining U can be deleted. A valid witness never
needs a trailing unresolved step after the final mandatory operation, since those
trailing calls can instead be deleted; therefore this stopping rule is complete.
The empty R case is immediately linearizable by deleting every unresolved call.

Any suffix depends only on the selected set and full semantic state. A node cached
**after all its children fail** is safe to prune on re-entry. We never memoize a
partially explored node as exhausted. Time/state/transition interruption bubbles
out as `unknown`. The explicit stack avoids Python's recursion depth limit.

## Safe partitioning, including atomic multi-key operations

For keyed registers, the model state is a product of per-key state factors. Each
operation declares a footprint of every key it observes or modifies. Union-find
joins all keys in any one atomic operation; connected components are disjoint.
The concrete model's step only reads/writes that footprint and returns values from
it. Each whole operation therefore belongs to exactly one independent component.
Herlihy–Wing's object locality theorem applies to these component objects.

An impossible component proves the whole history impossible. Successful component
witnesses are merged using both their local orders and **all** original cross-
component real-time edges. A cycle is a checker invariant error, never a pass.
The merged witness is replayed against the full original model and initial state.
We do not partition queues by element value, sets by member, arbitrary plugin
models, or across connected atomic footprints.

The concrete counterexample `examples/atomic-torn-read.jsonl` writes `{a:1,b:1}`
atomically and concurrently reads `{a:1,b:0}`. Its two per-key projections each
pass, but the atomic history must fail: the snapshot is neither before nor after
the write. `test_cross_key_projection_would_hide_failure` demonstrates both the
false-positive naive split and our correct one-component result. A second test
joins overlapping `{a,b}` and `{b,c}` footprints transitively, retaining `{d}` as
an independent component and replaying the merged result.

## Independent replay and oracle

`replay.py` checks history digest/model, operation coverage, duplicates, deleted
operation eligibility, every global real-time edge, successful results, plugin
post-state choices and final state. Its four built-in evaluators are direct,
separately written sequential code; it does not import search logic, memoization
or partition functions. It shares the strict parser and model argument validation,
so it is not independent of input schema validation.

`tests/oracle.py` parses event structure independently and explicitly enumerates
unresolved subsets and every permutation, then filters real-time violations and
uses a third direct sequential evaluator. It imports none of the checker modules.
188 original histories (128 seeded across four models, 48 exhaustive read-output
combinations across three interval patterns, 12 known-answer examples) are compared
to three search modes; every successful witness is independently replayed. Sixteen
of the seeded histories have eight operations. This is bounded evidence, not a
proof that no implementation bug exists.

## Reduction contract and its important limit

A reduction keeps the same initial state and takes a subsequence of the original
events, deleting whole calls and their response/info record. Surviving events are
not re-timed or re-sorted. Thus all real-time relations between survivors remain
unchanged, event pairing is valid, and logical clients remain well formed. A trial
is accepted only after exhaustive `nonlinearizable`; unknown is never accepted.
Repeated single deletions restart after every change because validity is not
monotonic under deletion. Only a final pass of fully decided, legal single-deletion
trials yields `one_minimal`.

This is **a formal failing subhistory**, not necessarily an independently realizable
execution of the original implementation or a causally complete failure explanation.
For example, deleting writes can leave a read whose value has no remaining producer.
The real set race in `artifacts/demo/set-racy.reduction.json` exhibits this: its
formal one-minimal subhistory is the final nonempty snapshot alone. We retain the
full recorded history, report this limitation and do not describe that reduced
file as a reproduction of the lost-update race. V3 now supplies an optional explicit dependency document and dependency-closed
deletion, with this observed example as motivation. The original formal mode and
its evidence are retained. The new mode is documented in
[dependencies.md](dependencies.md); it guarantees declared retention constraints
and one-root-closure minimality, not actual causal replay. Neither arbitrary causal dependencies nor a
smallest cardinality counterexample are inferred by V1.

## Claims deliberately bounded

A finite witnessed history does not prove an implementation linearizable for every
execution. Exhaustion relies on the selected model and accurate invocation records.
Incorrect operation semantics, a lossy recorder or missing completed operations can
invalidate conclusions. The embedded SHA-256 detects correspondence and tampering;
it is not an authenticity signature. Diagnostics are bounded samples; they are not
standalone machine-checkable exhaustion certificates. Only successful witnesses
are independently replayable certificates in V1.
