# 逐帧典藏 · Frame Reliquary · independent release recheck

Reviewed source commit `a9047b62d6abb04b23603d8b8614685a77845854`. Independent reviewers: /root/p12, /root. The project owner is /root/p05.

Independently reran the 11 tests and the full FFmpeg archive audit on an isolated checkout. The malformed gamma and illegal transparency regressions are now rejected before publication. Valid metadata-bearing outputs reopen; comparing seven composed planes verified all 228,480 RGBA pixels and the authored 97/60 s timeline. The archive checker detects one altered pixel even when the manifest checksum was updated. The eight-bit sample-depth limit is explicit.

[Complete clean-archive command output](P05_testlog.txt). The V1 reports in this folder identify originating findings and roles.
