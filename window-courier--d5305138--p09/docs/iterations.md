# Actual phases and recovery

## Original V0 / V1 (historical, version 1.0.0)

Before the environment replacement, original V0 actually falsified modulo-only
old-packet safety. Original V1 implemented the complete CLI, 21 tests and 288
conditions. The owner reported the source-list file hash e142ee02878cb2825275165000733a2335d36b0950e6a9085855b241e033caf1.
Those local files were subsequently lost before remote preservation. These are
historical facts from the retained conversation, not current verification.

## Recovery V0 / V1 (new freeze, version 1.0.1)

- Goal: restore the complete same project without reclassifying old logs as new
  execution, then revalidate every promised workflow in the replacement runtime.
- Restored design and frozen experimental protocol first; reran the V0 assertion
  before restoring production code. It failed as expected with 00 replacing 08.
  Fresh stderr is in `evidence/recovery/v0-red.txt`.
- Restored finite wire fields, sender/receiver, fault rules, deterministic heap,
  TTL, independent per-frame timers, FIN/re-ACK behavior, budgets, full drain,
  byte oracle, bundle/replay, all five CLI commands and professional diagrams.
- Restored 21 semantic and CLI tests; expanded existing cases to reject bool/int
  replay fact substitutions and non-file input. Version 1.0.1 includes these
  small input-hardening differences, so byte-identical restoration is not claimed.
- Current real tests: 21/21 pass in retained 0.889 s run. New full frozen matrix:
  288/288 pass, 1.908088 s; every row retained, no failing seeds suppressed.
- Current demo: 12 actual CLI commands. Main 513-byte case succeeds across eight
  wraps and three retransmissions. Old DATA and ACK baselines fail; protected
  counterparts succeed; failure replay is exact and still returns failure.
- Current install: built/installed 1.0.1 without runtime dependencies, then
  executed installed entry and a 256-byte transfer outside source cwd. Imported
  module path was verified to point into installation.
- Current visual check: generated actual-event SVG and Matplotlib PNG, then
  opened PNG. Labels, chronological tick values, crossed duplicate arrows and
  dropped endpoints are readable. Self-review only, no browser test or independent
  visual approval was invented.
- Source batches were reported to root as they became stable, before all evidence
  was finished. Root alone controls Git and remote preservation.

## V2 — actual historical independent review, raw evidence subsequently lost

Original independent reviewer `/root/review_systems` completed V1 with historical
verdict pass. Reviewed commit `232a981f5040e809bd32fcb35ebc4169e627021e`, tree
`0475a40ffa131bdde32760404586240d02a10de7`, canonical 94-file source
`43482603f8c00feb61078d661a02f343809bf3848edbbc04765e66fd3147771e`.
A second filesystem loss removed the raw reviewer scripts/logs before remote
preservation. The reviewer restored `reviews/systems-v1.md/.json` as an honest
history with current evidence status **unable_to_verify**. The author has not
replaced it with self-approval or manufactured old command records.

No historical Important/Critical issue was returned for implementation repair.
The reviewer identified actual stale-wire negatives as a useful basis for
fixed-input/config witness reduction. Root authorized this substantive V3.
Final review must run again on a new immutable target.

## V3 — implemented, version 1.1.0, pending fresh independent final review

### Design and actual red

Read current source, complete phase/owner history, original reviewer summary
and execution contract. Read the authors' Zeller/Hildebrandt PDF II.C and
III.A–C. Freeze reducer-design.md and reducer-experiment-protocol.md before
implementation. Actual experiments/v3_tx_retarget.py removed an early DATA
duplicate but retained original tx4 loss: tx4 changed from DATA to ACK. The
same-wire assertion failed. evidence/v3/tx-retarget-red.txt retains actual
stderr; this is a protocol-event mismatch, not a missing-module placeholder.

### Substantive implementation and green

Add portable bound witness export/edit/run, observable full-wire/occurrence
guards, exact output/error predicate, bounded complement deletion, final
single-deletion audit, certificate persistence and a separate reexecution
checker. The green test follows the intended DATA to its new tx3 position.
Original sender/receiver/wire/oracle source is unchanged. Optional channel
selection is mutually exclusive with fault scripts and strict replay. Every
candidate produces a complete ordinary replayable decision trace.

Five new CLI commands support editing, saving, reopening, replay, reduction
and verification in separate processes. Reducer budget, simulation drain budget
and unresolved final neighbors produce unknown. Exact class/length/hash/first
mismatch bytes prevent replacing the original error with a different failure.

### Actual verification and discoveries

- Final35 tests passed, retained3.090s, preserving all21 V1 tests and adding14.
  The initial new test incorrectly expected a contiguous ACK-error suffix;
  buffered05 survives after aliased08. Old V1 actual bytes/events confirmed
  0001020308050a0b. Corrected the test expectation, not product behavior.
  evidence/v3/first-reducer-tests.txt retains that actual failed run.
- Fresh1.1.0 frozen matrix:288/288 passed,2.789618s. Its deterministic rows match
  the prior correct matrix, but version/environment/timing are newly executed.
- scripts/audit_reducer.py imports no product module. Its own finite-wire state
  model, struct/zlib codec and sorted-list event queue predict every decision
  and recovered byte. Final evidence/v3/exhaustive-final contains132 actual
  subset executions and147 CLI commands: DATA6-to-1 in7 reducer runs; ACK6-to-2
  in12; bounded ACK unknown after5 because a final neighbor cannot drain by50.
- First exhaustive report called the smallest observed target size an
  exhaustive minimum even with an unknown subset. Refined that report label:
  separate global-minimum field is null whenever any subset is unknown.
  Production always stayed unknown and never claimed global minimum. Reran the
  entire audit into exhaustive-final; old raw observations remain in exhaustive.
- Final34-command workflow exercises edit/save/reopen, strict failing replay,
  reduction, fresh certificate checks, zero/one/two-run budgets, verifier budget,
  wrong input/config/error class, recomputed-hash valid-CRC wrong wire, forged
  ledger and unknown-to-minimal rejection. Existing outputs stay intact.
- Reexecuted the original12-command V1 demo on1.1.0:513-byte/eight-wrap success,
  both unsafe/protected negatives and exact successful/failing replay.
- Actual install1.1.0;11 isolated-cwd subprocesses confirm installed provenance,
  311-byte impaired transfer and installed witness edit/run/reduce/verify. Raw
  logs and resulting bundles persist; build/dependency caches removed afterward.
- Generated and opened actual-data PNG. First left label clipped; fixed its
  placement and added DATA payload hex to distinguish same-address guards,
  regenerated and opened final PNG. First demo remains as development history;
  its misnamed summary binding field is explicitly documented. No browser or
  independent visual approval is claimed.

### Current boundary and handoff

The result is 1-minimal under one whole-intervention deletion, not global
optimization or a general causal proof. Only selection changes are searched.
Same raw ACK strings in seq-only mode have observable occurrence identity;
no absolute receiver index is introduced. Candidate results are cached in
memory; run/event limits are not total-RAM or wall-clock quotas. Mutable review,
report/evidence metadata are excluded from the owner source mapping to avoid
recursive binding. Root assigns the final canonical source pin and reviewer.

## V4 — not claimed

No independent V3 finding/fix/recheck cycle has occurred. Author debugging and
report corrections are V3 development, not invented V4. If review returns a
consequential issue, the original owner will fix it and the reviewer will
reexecute the trigger on a newly pinned target.
