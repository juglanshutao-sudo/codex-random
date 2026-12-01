# 限长码窑 · Prefix Pottery · independent release recheck

Reviewed source commit `acb547bdf68d1dd0c49ac5aa8af7722789ef4909`. Independent reviewers: /root/p15, /root. The project owner is /root/p12.

The isolated run passed ten tests, including the original large-number boundary report and preserved-output checks. The verifier regenerated the five original demonstration artifacts byte-for-byte. An independent tree optimization agreed with the package-merge primitive on 209 small cases and 20 larger cases. Twelve larger cases cost strictly more under the cap. The exact audit documents its limit of 256 symbols and 16 bits.

[Complete clean-archive command output](P12_testlog.txt). The V1 reports in this folder identify originating findings and roles.
