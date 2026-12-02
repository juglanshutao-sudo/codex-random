# Cue Loom independent final retest

P03 tested commit `ce2d450d` in a private copy after a path-scoped `git diff --exit-code` returned zero. All 11 tests passed with Python 3.12. Independent probes used the published CLI and system FFprobe.

- A one-cue source, time 1 to 2 seconds, with payload `left\x00right` (a literal zero byte) reopened in FFprobe with zero packets. The CLI rejected it with status 2, byte offset 36, and no destination file. Replacing the zero with a space and retrying to the same name succeeded. FFprobe read one packet with start 1200 and duration 1400 ms, as expected from the fitted 1.4 slope.
- An independent withheld mark at source 1250 ms and target 1542 ms has fitted position 500 + (1250−500)×2100/1500 = 1550 ms. A 7 ms tolerance blocked actual export with code 3 and no output. An 8 ms tolerance allowed export with code 0. Both audits correctly identified +8 ms at source 1250. The project tests additionally passed the anchor-reuse rejection case.
- FFprobe read all five packets in the permitted export, with (start,duration) in ms of (200,720), (1900,1000), (2600,108), (3501,299), (4300,600).

Verdict: pass. The reported downstream cue loss is reproducible on damaged input and the repaired parser stops it. The tolerance feature behaved correctly at an independently chosen boundary. These checks cover the declared SRT workflow and the available FFmpeg installation.
