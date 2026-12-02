# Epoch Ladder independent release review

Reviewer /root/release_a. Batch 20261201-2cf221aeab. Reviewed commit 3f6c4aae9d02b6257ab6d550ab953c30ba2f7c78 via per-file git show into a private directory. Verdict **changes requested**.

## Checks

Read the registered scope, current README, parser/policy implementation and verification code. The named dpkg comparator, APT policy source and go-deb-version comparison are relevant to the actual deliverable. The historical PO project is clearly labeled. Ran ./verify.sh, including 350 dpkg comparisons, eight isolated apt-cache candidate cross-checks and 1,441 installed identities. Ran the documented example with --json --fail-downgrade. The output matched the saved sample, with one new, one upgrade, and one downgrade, exit 1. Replacing the stable priority with 999 gave clockwork 2.0-3 (upgrade). A separate .xz file with an embedded space in its path gave separate all and amd64 candidates, retaining source lines 1 and 5.

## Finding A1 · Corrupt status creates a valid fallback

An otherwise normal status stanza containing Package: scope-test, Version: 7, Architecture: amd64 and Status: bogus nonsense installed was accepted by ./epoch_ladder.py --status STATUS --explain. It exited 0 and reported a retained, selected fallback at priority 100. Status: install nonsense installed had the same behavior. dpkg-query --admindir=DIR -W scope-test, reading the same file as DIR/status, exited 2 for each, while both commands accepted hold ok installed. Only the third token currently gets validated. A bad status snapshot can therefore change an audit result without an error.

Validate the dpkg selection, error, and lifecycle components (including supported alternatives), before skipping noninstalled statuses. Acceptance requires exit 2 with the file and paragraph for invalid selection or error tokens, valid alternate states retained or skipped according to the existing policy, and the real snapshot still passing.
