# Invite Ledger development rounds

## V0 · Can a late invitation revive a cancelled event?

The reducer groups organizer messages by UID and typed occurrence identity, folds equal ranks into sets of candidates, and selects the greatest numeric sequence and UTC timestamp. A retained series cancellation can suppress older exceptions even after a later re-invitation. Four executable tests use reversed arrival, exact duplicates, every permutation of a contradictory head revision, a single cancelled occurrence and a re-opened master. The test transcript is in [evidence/v0.txt](evidence/v0.txt).

Run from this directory with Python 3.12.14.

```sh
python3 -B -m unittest discover -s tests -p test_reconcile.py -v
```

## V1 · Read an organizer inbox end to end

Added a UTF-8 content-line reader, typed occurrence/date validation, method and organizer checks, and a CLI with text, JSON, provenance and atomic file output. The example inbox and separate contradictory-location pair take these paths through the public command. The tests include cropped/folded Unicode boundaries, conflicting locations, an output file surviving an invalid input, typed occurrence identities, shuffled and repeated messages, and rejecting two organizers claiming the same UID. The reports are reproducible from the README commands. [V1 test run](evidence/v1-tests.txt) · [Full sample ledger](evidence/inbox.json) · [Conflict details](evidence/conflict.json)

V1 is the independent-review baseline. One VEVENT per message and the omission of named timezones bound this initial version.

## V2 · Validate recurrence identity against master history

Independent peer finding P07-P1 on V1 `515fdc0af6f3ed919cc02c9011fef272585cbf94` used a date-only cancellation for the shipped UTC master. V1 published a resolved cancellation with exit 0. The author reproduced the issue across all six mismatched DATE/UTC/floating combinations. V2 compares the exception to the dated master in force at its revision; a differing or ambiguous type aborts the batch. Old overrides survive in history when the master changes date form. A detached cancellation is still admissible. A separate growing-inbox test runs the CLI first on the unknown cancellation alone and again after adding a lower-sequence invitation. Both show the same tombstone. The author reran 15 tests. [Review](REVIEW.md) · [Author V2 test run](evidence/v2-tests.txt) · [Temporal regressions](tests/test_temporal.py)

## V3 · Process a multi-component scheduling attachment atomically

The independent root review of V1 observed that its single-VEVENT reader excluded a master and detached exceptions delivered together. V2 still rejected both new valid bundle fixtures on the second VEVENT. V3 reconciles all five components in those two attachments; its four effective decisions and complete rank histories match the independently split five-file input after removing delivery provenance. JSON now identifies the exact file and one-based VEVENT number for each candidate. A wrong UID or invalid date on the last of three components exits 2 without changing the preexisting report. A competing valid attachment exits 3, publishes both candidates, and identifies the exact conflicting component in each file. All 18 author tests passed. Named zones, range updates, nested alarms and recurrence expansion remain outside the documented profile. [Bundle fixtures](examples/bundles/) · [Bundle comparison and failure tests](tests/test_bundles.py) · [Author V3 run](evidence/v3-tests.txt) · [Rendered text report](evidence/bundles.txt)

The independent recheck is recorded in the batch's [project review index](REVIEW.md) and release evidence.
