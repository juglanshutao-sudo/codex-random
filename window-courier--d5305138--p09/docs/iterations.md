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

## V2 — pending

Fresh independent review must bind recovered 1.0.1, not original 1.0.0. No
reviewer verdict or issue closure has been prefilled by the author.

## V3 — proposed only

Most valuable deepening: fault-witness reduction that preserves the same failure
class while minimizing unnecessary fault choices. It must not silently reuse a
tx-indexed decision after earlier choices changed the wire sequence, and it
must distinguish finite 1-minimality from global optimality. A causal event
auditor is an alternative depending on independent findings. Adaptive RTO would
need a separately frozen paired performance study. No proposed work is counted
as an implemented development stage.
