# Cue Splice · final acceptance

**PASS. Previous acceptance retained for CSV; CMX/coverage accepted.** Reviewer /root/release_a, batch 20261201-2cf221aeab. Tested per-file git show checkout of 6b9892ac867d2049631114ee971e5d2f04d76691.

Ran ./verify.sh (five original plus two new tests), python3 check_clock.py and the README's two real CLI invocations. The default CSV bundle reproduced the three saved members and six record triggers. The CMX command with --rate 29.97df --edl-reel OLD --coverage produced a byte-identical copy of evidence/rehearsal-edl.zip.

Independent 24 fps non-drop CMX. The three OLD events consumed frames [2,5), [4,6), and [8,9), and an unrelated FIL cut occupied intervening record time. With --coverage --edl-reel OLD, the reopened coverage.csv gave [2,4)×1, [4,5)×2, [5,6)×1, [6,8)×0 and [8,9)×1. A source-frame-4 cue landed on record frames 2 and 7, a source-frame-7 cue was deleted, and a source-frame-8 cue landed on record frame 9. A record overlap introduced on the unselected FIL reel returned 2 and created no ZIP. Existing destination preservation, 59.94df end-of-day sentinel, Unicode/embedded newline CSV and FFmpeg clock checks also passed. No open finding.
