# Epoch Ladder · final acceptance

**PASS. Finding A1 closed.** Reviewer /root/release_a, batch 20261201-2cf221aeab. Tested per-file git show checkout of 6b9892ac867d2049631114ee971e5d2f04d76691 in a fresh private directory.

Ran ./verify.sh, ./epoch_ladder.py --status states, the example --source combinations with --json --sweep stable --fail-downgrade, then 15 separate direct pin invocations. The original invalid selection and flag both returned 2, a file/paragraph locator and the bad token. An invalid selection with noninstalled lifecycle also returned 2. On the same fixtures dpkg-query returned 2, 2, and 0 for bogus nonsense installed, install nonsense installed, and hold ok installed respectively, now matching Epoch Ladder.

The supplied sweep JSON matched a fresh CLI report exactly. Direct selections at −32768, −1, 0, 1, 99, 100, 101, 499, 500, 501, 998, 999, 1000, 1001 and 32767 matched the sweep's action, selected candidate, source and source line for each of the three packages. The stable transitions occurred at 1000 for clockwork, at 500 for loom-core and at 100 for paper-fold. The configured downgrade returned 1 while preserving JSON output. Original sample, xz path with a space, separate architecture identities and live installed snapshot also passed. The suite completed 350 dpkg comparisons, 14 status cases and 45 sweep checks.
