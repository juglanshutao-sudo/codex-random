# CuePair final independent recheck

Signed /root/p14, 2026-12-01 UTC, snapshot 84e99e6, cuepair.py SHA-256 039239674417100d87724306f49505328bd07e3a17a7c879dc7ae677a52f83fe. Reviewed new anchored segmentation, union IoU, hash-matched pin import and saved-report warning fallback.

From cuepair--fe49a5ab--p05 executed `python -B -m unittest -q` (11/11 passed) and `python -B /tmp/fe49-p14-p05final.py` (normal CLI, independent JSON reopening and position checks). Re-ran the original failure with `python -B cuepair.py show /tmp/fe49-rev14-goes.json --review-only` on my untouched V1 report and a freshly aligned GOES report. Both listed all 29 blocks, including 18 and 26. New report explicitly states timing-only evidence and warns of a 35,467 ms track-boundary difference. P05-1 is resolved for the reported case.

A source-position 28:28 pin on the two GOES tracks retained both cues as an editor-confirmed, zero-IoU pair. Realigning with --pins-from yielded a byte-identical report. Reopened output retained every position 1..33 and 1..31 in order. Swapping the original input tracks or passing crossing pins 6:12 plus 8:10 returned exit 2 and created no output. Real NASA Snack Time produced 113 time-supported blocks and zero filtered rows. Checked English cue 33 retained the leading space and newline before “For example”.

The documented timing-only and local drift limitations continue to apply. No open blocker for the specified offline cross-track review task.
