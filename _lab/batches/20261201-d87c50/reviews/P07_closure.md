# 邀约修订簿 · Invite Ledger · independent release recheck

Reviewed source commit `2f918cdc5f3aefcfbeaeb1913fb607b5a7a2716a`. Independent reviewers: /root/p15, /root. The project owner is /root/p07.

All 18 tests passed from a fresh Git archive. The previously misclassified UTC/all-day cancellation and all six mismatched identity forms are now rejected. Matching detached messages and cancel-before-request remain supported. The multi-component tests cover bundle provenance, reconstruction of equivalent split messages, atomic failure on a bad last component and publication of a real conflict with a distinct exit status. Named time zones and recurrence expansion are explicitly outside the profile.

[Complete clean-archive command output](P07_testlog.txt). The V1 reports in this folder identify originating findings and roles.
