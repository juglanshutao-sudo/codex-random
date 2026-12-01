# 前向账簿 · Forward Ledger · independent release recheck

Reviewed source commit `999bac27bd797de5bec10c01cb86a9050b754db3`. Independent reviewers: /root/designscan, /root/sources, /root. The project owner is /root/p02.

Independent probes confirmed the accepted subnormal weights and near-one common observation now agree with the high-precision reference within the declared criteria. The nine tests and 744 registered method cases passed; the 56-condition precision stress exported 336 rows. Two extreme repeated-observation cases still exceed the relative criterion with binary64 log increments. Their finite errors and the working 420-digit evaluation path are documented. No general exactness claim is made.

[Complete clean-archive command output](P02_testlog.txt). The V1 reports in this folder identify originating findings and roles.
