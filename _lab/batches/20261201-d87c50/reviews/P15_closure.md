# 版本堰 · Version Weir · independent release recheck

Reviewed source commit `2e292c587945a44b86ddf909e4ec2ab5c99ce4d5`. Independent reviewers: /root/p12, /root. The project owner is /root/p15.

The clean snapshot passed 18 tests and reran the 245-interleaving comparison. In the original witness, both serial orders finish with a valid invariant, but one passes through a violating sum, now explicitly attributed to the responsible commit. An independent enumerator checked origin and writer identity over 72 fresh four-program schedules; all compatible serial orders matched, including 14 cycle cases and projection of 135 aborted transactions. The model handles in-memory point-key programs. See [independent script and observations](P15_peer_recheck.md).

[Complete clean-archive command output](P15_testlog.txt). The V1 reports in this folder identify originating findings and roles.
