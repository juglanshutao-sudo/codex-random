# V3 frozen evaluation protocol

Written before the reducer implementation and primary runs, 2026-12-02.

1. Red test: remove an early duplicate from a real V1 run, retain a later
   tx-indexed loss, and assert that loss still applies to the same raw wire.
   Expected falsification: it instead drops an ACK. Retain actual stderr.
2. Guarded green: make the equivalent edit with exact wire/occurrence guards;
   inspect resolved candidate decisions to establish same-byte application.
3. Preserve both V1 seq-only negatives: same-length old DATA substitution and
   stale ACK length shortfall. Epoch controls must still deliver exact bytes.
4. Add several irrelevant late/expired copies to produce reducible witnesses.
   Enumerate every subset of each small catalog (no product imports in the
   auditor), independently classify exact bytes, parse raw wire and CRC, and
   compare the reducer's final set and every neighbor to that truth table.
5. Exercise zero/one/finite/exact-sufficient reducer budgets, a candidate whose
   simulation stops before drain, mismatched failure class/exact erroneous
   bytes, changed input/config/binding, changed wire and extra/missing replay
   decisions, changed certificate with recomputed outer hash, output collision,
   and insufficient verification budget. Unknown must never become evidence
   for failure preservation or minimality.
6. Execute separate CLI processes: export, edit, save, reopen/run, strict replay,
   reduce, fresh reopen/verify, inspect and render. Preserve raw command argv,
   exit codes, stdout and stderr, complete source/best bundles and certificates.
7. Run all existing semantic tests and the existing frozen 288-condition matrix
   because the channel-selection extension touches the simulation path. Do not
   replace recovered V1 evidence. Keep new evidence under evidence/v3/.
8. Build/install outside the source working directory and exercise the new CLI;
   actually open a generated actual-data PNG. No browser execution is claimed.

Correctness is exact byte/wire/closure behavior, not only exit code. Counts and
timings are observations to fill after execution. Reducer effectiveness is the
number of whole interventions removed with the target unchanged, alongside
actual run count. Small exhaustive results do not imply a global guarantee for
larger instances. Default production output claims only declared 1-minimality.
