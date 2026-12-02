# V2 / V3 implementation plan and checks

2026-12-02, owner `/root/p12`. Independent review `systems-v1` is changes_required;
P12-SYS-001 remains open until the same reviewer rechecks a new immutable version.
The original report, probe and all V1 evidence will remain byte-for-byte intact.

## V2: event-time snapshots

Observed defect: Recorder retains caller references for initial state, arguments and
results; changing a reused request after successful write/read changes an already
returned History and flips the checker result. Fix the actual capture boundary:
validate and copy JSON values while recording the event, store internal detached
events, and copy the full event list under the recorder's event lock when returning
a History. Returning the implementation's result must keep its ordinary identity;
only the recorded result is copied. Invocation recording stays before function
execution. Separate histories and returned event-list views must not share mutable
values with the recorder or each other. Unsupported response data must not be
misclassified as a known no-effect operation.

Before editing production code: run the independent probe to a new directory and
new regression tests for request reuse, nested initial/args/results, mutation during
the measured function after invocation, detached returned histories, and concurrent
snapshot/operation ordering. Preserve red output. After correction: run the original
probe unchanged to another new directory; its old defect assertion is expected to
fail. Independently inspect its saved JSON for stable digest and legal before/after
results; do not call this an independent-review closure.

## V3: user-declared dependency closure reduction

Preserve V1 `formal` mode. Add a separate explicit dependency document bound to the
input history SHA-256, with directed `requires` relationships between operation IDs:
if operation B is retained, every operation A that B declares it requires is
retained. These are user-declared *retention constraints*, not automatically inferred
read-from edges or new linearization-order edges. The checker model, recorded event
order and initial state do not change. Cycles are allowed and mean an inseparable
retention group; self-edges, duplicate relationships, unknown IDs, malformed data and
stale history bindings are errors. Retention constraints do not assert physical
causality or replayability.

Removing A removes A and all transitive dependents in the current retained set.
Restart trial order after every accepted deletion, preserve the exact event
subsequence and initial state, and accept only an exhausted nonlinearizable trial.
A final pass must prove every distinct one-root dependency-closure deletion
linearizable before reporting `dependency_closed_one_minimal`. This is local
one-closure minimality, not smallest-cardinality or all-proper-subset minimality;
nonlinearizability is not monotonic under deletion. Unknown trials leave
`minimality: incomplete` and retain the last proved failing closed subset.

Output report includes explicit mode/guarantee, original dependency document and
normalized edges/digest, accepted deletion closures, all trial outcomes and a final
per-root audit with candidate digests. Export a projected dependency file bound to
the reduced history so it can be reopened and reduced again. Add bounded independent
`verify-reduction` that validates exact subsequence/initial-state/closure and reruns
the final failure and every advertised minimality trial; never accepts report text
as a correctness proof. It returns unknown under a verification budget.

## Frozen V3 validation matrix

- Reuse the captured V1 set-racy history. Pure formal mode must still expose the
  orphan snapshot. Declaring the snapshot requires both adds must retain the full
  meaningful three-operation group; record both results without claiming unique
  read-from or causal replay.
- Validation: unknown/self/duplicate edges, mismatched history hash, wrong data
  types, transitive chains, diamonds, cycles, empty graph, multiple components.
- Every retained event must equal the original corresponding event; initial state
  and every survivor real-time edge must remain unchanged. IDs are not renumbered.
- State/time/check exhaustion: no unknown deletion accepted; no incomplete result
  advertised as one-minimal. Verification receives its own bounded budget.
- Enumerate small directed dependency graphs and closed subhistories independently
  of production closure logic; validate closure and each final one-closure removal
  using the independently coded permutation oracle. Include an explicit case where
  local minimality does not imply global smallest cardinality, if found.
- CLI: persist reduced history/report/projected dependencies; reopen, verify and
  repeat deterministically (except elapsed times); malformed/tampered report is
  rejected; input/output paths remain distinct; wheel in isolated install runs the
  new workflow. Keep V1 wheel/logs and append V2/V3 evidence in new directories.
