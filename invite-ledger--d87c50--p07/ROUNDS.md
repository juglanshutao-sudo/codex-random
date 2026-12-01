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
