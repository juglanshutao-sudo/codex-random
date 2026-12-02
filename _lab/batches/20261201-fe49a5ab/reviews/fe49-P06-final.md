# ServiceFold final independent recheck

Signed /root/p14, 2026-12-01 UTC, commit 7ce499f, geometry.py SHA-256 f46595956b68e7632cd79eedd31c856d725f142a9b5bb30c37a20e8d67a66214, servicefold.py 7357b0a2944220a8737bc69da66853d9a852b974bf3ad26d516deeafc64bc47d. Inspected bounded pooling, segment partition DP and pruning bound, calibration anchors and declared residual computation.

From servicefold--fe49a5ab--p06 ran `python -B -m unittest -q` (14 pass), `python -B servicefold.py audit examples/reversed swapped --json`, and `python -B servicefold.py audit FEED 1001_20261130_Ke_1_0537 --json` on examples/hsl and the original 90 MB /tmp/p06-hsl.zip. Both HSL reports have identical bytes, SHA-256 eb59602b99977eeb68426ae95041f1b27f083926d80ab422e6c1ff4847e8aa43.

Recheck script `python -B /tmp/fe49-r14-verifyservice.py` independently recovered the reversed-stop optimum: both visits at the middle of the segment, rounded 555.98 m, total squared residual 222558.22562657 m². On 80 additional random four-stop/three-segment cases (seed 393), enumerated every nondecreasing segment assignment, all clipped contiguous group means and monotone assignments of those means. All 80 exact objective values agreed with the production fit to tolerance. P06-1 closed.

Altered the numeric distance unit and origin in the real HSL tables, applying d' = 13.75d + 70 to every nonblank declared stop and shape value. Reran the normal CLI. Each of 27 recalibrated declared metre positions, fit deltas and residuals was identical at report precision. The last producer value changed from 9.901 to 206.13875 but remained 9901.19 m with fitted-minus-declared −9.91 m and spatial residual 11.64 m. No blocking discrepancy remains in the local-geometry use case.
