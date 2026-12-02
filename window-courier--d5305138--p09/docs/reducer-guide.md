# Executable witness and reduction contract — 1.1.0

## Fixed experiment, editable selection

`witness-export` accepts a complete drained run with an actual byte mismatch.
It strictly reexecutes the original decisions and checks all four core file
hashes and statistics. It then executes the full guarded policy and requires
identical decisions, events, output and statistics before writing the witness.
Passing or budget-incomplete runs cannot be exported as byte failures.

The portable JSON carries original bytes in strict base64, original manifest
and full decisions, original Config, clean copy policy, exact failure predicate,
and `selected`. Its immutable binding covers every field except `selected` and
the binding hash itself. A separate input hash and canonical Config hash are
checked as well. Changing a field and recomputing a hash does not bypass the
original executable replay; a modified valid-CRC DATA packet still disagrees
with what the sender actually sends.

Only selection edits are supported. `witness-edit --disable ID --enable ID`
checks identifiers and saves a fresh JSON; it explicitly reports that execution
has not yet happened. The next process's `witness-run` verifies the original
then runs the selected policy. Manually editing only the sorted, unique
`selected` list has the same semantics. `--witness` in certificate verification
anchors the entire independently retained edited witness, including selection;
a pre-edit witness with another selection is intentionally a different anchor.

## Observable-wire correspondence

The original `d000009` ID means “the catalog entry derived from original tx9”.
It never means “apply to candidate tx9”. The guard key is full raw wire bytes
plus the 1-based occurrence count of that exact byte string. The wire includes
type, finite epoch/seq, payload length, actual payload and CRC. DATA with the same
seq but different payload is therefore a different guard key.

An intervention is a whole original copy vector different from one intact
copy at `Config.delay_min`. A selected guard reproduces that vector and label;
a disabled guard uses the clean vector. An originally clean record keeps its
label. New wire occurrences absent from the original use the clean vector.
Candidates do not sample RNG, even if the original Config records stochastic
loss parameters; the complete original realized decisions are now the fixed
diagnostic input. These parameters remain immutable provenance.

Selected guards that never occur are reported in `unmatched` and have no effect.
They are not silently retargeted and do not by themselves make an otherwise
fully executed experiment unknown. Removing such a guard is a valid deletion
under this policy. Identical ACK strings across unsafe seq-only wraps remain
indistinguishable except by observed occurrence. The policy promises no hidden
logical-frame correspondence or counterfactual retransmission numbering.

The new selector exists only inside the channel. Sender, receiver and wire
format are unchanged from V1; receiver inputs remain raw bytes only. The red
experiment demonstrates why an old tx number is insufficient: after removing
an initial DATA duplicate, original tx4 DATA becomes candidate tx3 DATA, while
candidate tx4 is an ACK. The green test confirms the loss still follows the
same DATA bytes at its new tx number.

## Exact outcomes, not generic unsuccessful exit

The failure predicate is `exact-completed-output-v1`. A target includes:

| Field | Required meaning |
|---|---|
| failure_class | byte_substitution, length_shortfall or length_excess |
| input_bytes | Bound original byte length |
| recovered_bytes / recovered_sha256 | Exact erroneous output identity |
| first_mismatch | First differing byte or the first missing/extra position |
| expected_byte / actual_byte | Exact byte there, or null beyond an end |

The run must also be drained, protocol complete, and have a structurally valid
delivery/closure trace under the independent byte oracle. It becomes
`target_failure` only when the entire predicate agrees. A completed different
error is `different_failure`; exact source delivery is `pass`. Simulation time
or event limits, incomplete closure and inconsistent delivery traces are
`unknown`. Incomplete data matching the target's current prefix never qualifies.

Timing need not match the original, since removing network interventions can
change it. The exact erroneous bytes must match. The ACK negative demonstrates
why this is stronger than “8 bytes recovered”: its output is
`0001020308050a0b`, including an earlier buffered `05` flushed after aliased `08`.
Replacing it with a different 8-byte output would fail the predicate.

## Search and explicit budget accounting

The search tries deleting complements of progressively finer partitions, caches
identical selected sets, and finally audits every single deletion from the
current best set. Only target_failure is accepted. Any accepted single deletion
restarts the final audit for the new set. Larger deleted sets may change
behavior non-monotonically, so old neighbors of a larger set do not establish
minimality of a smaller one.

`reduce --max-runs N` counts actual simulations, including one original strict
replay and one initial guarded run. A cached record does not consume another
simulation. N=0 saves an unexecuted unknown certificate; N=1 only validates the
original. N=2 can establish the initial failure without enough neighbor runs.
`max_time` and `max_events` are exactly the immutable Config values in every run.

A final known passing or different-failure result for **every** one-item
deletion supports `one_minimal`. Any unexecuted or unknown neighbor leaves
`unknown`. The declared neighborhood removes one whole copy-vector intervention
to the explicit clean policy. It does not shorten delays, remove individual
copies, mutate source/config or establish global/cardinality minimum. Even a
small-instance exhaustive audit finding the same global size does not upgrade
the production algorithm's general claim.

Original budget failures retain the original/best witness when established;
they do not overwrite the best with an incomplete candidate. No best bundle is
created when its failure has not actually been reestablished. An edited initial
selection that passes or produces a different failure yields `not_target`.

`verify-reduction --max-runs N` has its own budget. It checks immutable witness
bindings, strictly reruns the original, executes every claimed unique candidate,
compares actual wire/event/output/stat fingerprints and observations, then
checks exact final-neighbor coverage. It does not run the deletion search or
accept a saved verifier verdict as truth. On insufficient verification budget,
`integrity_verified=false`, `one_minimal_verified=false`, `status=unknown`.
A complete audit of an honestly unknown certificate may report
`integrity_verified=true` while keeping `status=unknown`; this is not a proof of
minimality. A zero-run certificate still requires one original replay to audit.

## Saved artifacts and exits

| Reduction path | Contents and presence |
|---|---|
| witness.json | Complete original experiment and edited selection, always saved |
| certificate.json | Bindings, scope, run budget, executed ledger, best reference, neighbors, explicit status |
| original/ | Original four core artifacts and original manifest, once original replay ran |
| initial/ | Initial selected execution once budget permits |
| best/ | Best exact reproduced failure, only when actually established |

Each bundle remains compatible with existing replay/verify/inspect/render.
Candidate ledger records include actual matching guards, unmatched guards,
oracle details, precise signature, full four-file hashes and statistics hash.
Non-best candidates are reproducible from the complete witness/selection and
their recorded fingerprints; their full event files are not all persisted.
The reducer currently caches full candidate results in memory. Large source or
event budgets combined with many candidates are costly; this is a bounded
diagnostic tool, not a streaming million-event reducer. Limits: 16 MiB source,
100000 baseline decisions, 1024 interventions, 0–10000 reducer/verifier runs.
These are count/size limits, not a wall-clock or total-RAM quota.

| Command family | 0 | 3 | 4 | 5 |
|---|---|---|---|---|
| simulate / replay / verify | Exact complete byte transfer | Byte error or incomplete transfer | Replay/integrity divergence | Unused |
| witness-export / witness-edit | Artifact saved | Unused | Original replay divergence | Unused |
| witness-run | Exact target failure reproduced | Known pass/different error | Original replay divergence | Unknown |
| reduce / verify-reduction | Declared 1-minimal result/certificate verified | Initial selection is not target | Forged/divergent certificate or original | Unknown or insufficient run budget |

All families use 2 for malformed input, invalid parameters or file errors.
`--json` is machine readable; error details go to stderr. Every output needs a
fresh path. Editing does not itself execute. Hashes are not signatures: coherent
replacement of the whole original experiment is a new experiment, not something
internal hashes can authenticate. Preserve an independent witness/source anchor.

## Evidence and visual reading

`scripts/audit_reducer.py` imports no product module and uses its own struct/zlib
codec, finite receiver frontier, sender window and sorted-list event loop.
For 132 actual candidate CLI executions it independently predicts every wire
decision and all recovered bytes. Its exhaustive subset truth table validates
the two completed local certificates and the unknown boundary. The script is
author testing; final approval remains the independent reviewer's job.

`scripts/reproduce_reduction.py` performs the 34-process persistence/edit/replay/
tamper flow. `scripts/render_reduction.py` reads actual saved input/output and
catalog decisions; it compares exact bytes and retained interventions. The
first image exposed a clipped left label, fixed and regenerated in the final
workflow. The final PNG was actually opened. SVG and PNG are rendered evidence,
never browser screenshots. Four plausible presentation choices were considered:
sequence timeline, candidate-search tree, byte heatmap and side-by-side guard
ledger. The shipped comparison combines the byte heatmap and guard ledger;
existing timeline SVG remains available for causal timing inspection.
