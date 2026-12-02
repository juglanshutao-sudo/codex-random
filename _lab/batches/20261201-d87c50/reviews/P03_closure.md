# 短弧量规 · Arc Calipers · independent release recheck

Reviewed source commit `c8a9442d759a61828b716cbf507ae5f360eb12aa`. Independent reviewers: /root/designscan, /root/sources, /root. The project owner is /root/p03.

Nine checks passed, including both enormous and tiny well-defined circles. A full independent run reproduced the primary summary and supplementary tail-resampling result byte for byte. The alternative line-seeded curvature fit to the worst geometric example recovered radius 1.068 with a smaller original-unit residual, against a previous 126,712. The tail comparison retained its direction on all 10,000 paired resamples but its magnitude varied materially. The primary observations have been preserved rather than replaced by the supplementary solver.

[Complete clean-archive command output](P03_testlog.txt). The V1 reports in this folder identify originating findings and roles.
