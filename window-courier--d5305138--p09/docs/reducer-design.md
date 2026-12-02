# V3 design freeze — bound, executable fault witnesses

Frozen before reducer production code on 2026-12-02. Target version 1.1.0.
This extends recovered V1; it does not replace the finite wire identity model.

## User problem and invariant

A saved failure may contain many irrelevant loss, duplication, corruption and
delay choices. Removing one choice changes later transmission order. A reducer
must never transfer the next original tx-indexed choice onto a different packet.
It must preserve a named failure, not merely an unsuccessful exit code.

The artifact fixes original payload bytes, every Config field, the original
strictly replayable decision trace, and an exact completed-output predicate.
The predicate includes failure class, recovered length and SHA-256, first
mismatch and expected/actual byte there. Classes are byte substitution, length
shortfall and length excess. A budget stop is unknown even when its partial
bytes happen to match a target. Timing may change; the final erroneous bytes
and complete, drained closure must not.

## Candidate semantics

The explicit clean channel delivers one intact copy after Config.delay_min.
An intervention is one original transmission's entire copy vector differing
from that clean vector. Removing it restores the clean vector. Payload, Config,
individual delay values and copy contents are not search dimensions. Config's
random-channel parameters remain bound provenance; candidate execution uses
this explicit deterministic policy instead of sampling RNG.

Match each intervention by the **entire original wire byte string and its
one-based occurrence among identical wire strings**. The channel can observe
these facts; neither endpoint receives them. An unmatched guard has no effect.
It is recorded, not transplanted to a different wire. Identical ACK strings
across unsafe seq-only wraps are indistinguishable except by observable
occurrence; no hidden generation is inferred. Removing choices may alter which
identical occurrence exists. This is the declared experiment semantics, not an
unobservable correspondence between logical frames.

Retain original labels on unchanged choices so the all-enabled guarded policy
must exactly reproduce original decisions, events, bytes and statistics. Each
candidate generates its own complete resolved trace and can use ordinary
strict replay. Original tx IDs name catalog entries only; they do not match
candidate transmissions.

## Search, budgets and certificate

Use deterministic complement deletion with increasing granularity, a cache of
exact selected sets, and a final single-deletion audit. Accept a deletion only
when a fresh, completed run matches the exact target predicate. Restart after
an accepted deletion; all final neighbors must refer to the final retained set.
No monotonicity assumption is made.

The reducer run budget counts each actual simulation, including one original
strict replay and the initial guarded execution. Zero is allowed. Simulation
event/time bounds remain those of the bound Config. Unknown neighbors cannot
support a minimality claim. Completed means only **1-minimal under removal of
one whole intervention from the final set**. It means neither global minimum,
minimum bytes/delay/copies, nor a proof of root cause.

Save a portable original witness, original replay bundle (when budget permits),
best failing bundle, all executed candidate observations and fingerprints, and
a certificate with exact input/config/target/selection bindings and final
neighbor references. The verifier reexecutes original and every claimed run,
checks the actual wire/event/output fingerprints, then separately checks every
single-deletion neighbor of a claimed 1-minimal result. Verification has its
own explicit run budget. Hashes provide integrity and binding, not signatures;
an optional externally supplied original witness anchors provenance.

## Complete CLI and implementation boundaries

`witness-export` creates an editable portable JSON from a strict failing bundle;
`witness-edit` enables/disables named interventions without changing bindings;
`witness-run` reopens it and saves a normal replayable run;
`reduce` saves the bounded search; `verify-reduction` reexecutes its claims.
Existing simulate/replay/verify/inspect/render remain available. Every output
requires a fresh path. CLI success for witness-run means reproducing the bound
fault; ordinary transfer verify still correctly fails on that same bundle.

Only channel decision selection needs an optional callback. Sender, receiver,
wire format and V1 oracle are unchanged. New failure classification uses the
independent byte/delivery oracle, not protocol success alone. A separate small
exhaustive subset auditor will import no product module and compare real CLI
outputs against original bytes and independently parsed wire/CRC.

## Primary basis, not novelty

Actually read Zeller and Hildebrandt, *Simplifying and Isolating
Failure-Inducing Input*, IEEE TSE 28(2), 2002: authors' PDF sections II.C and
III.A–C, definitions 8–10 and the algorithm/proof discussion, on 2026-12-02.
https://www.st.cs.uni-saarland.de/publications/files/zeller-tse-2002.pdf
The paper distinguishes unresolved tests and 1-minimality from a global
minimum. This implementation independently writes a bounded deletion search;
it is not novel delta debugging or copied paper source. Our certificate is
deliberately stricter: unresolved final neighbors prevent a 1-minimal claim.
The source is cited, not redistributed; no third-party implementation is used.
