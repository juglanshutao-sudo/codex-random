# Detentbench independent release review

Project 20261201-3b56c536-P14. Reviewer /root/review_studio. Commit 0d07325c638d6d080a30adf775596d27b412fb40. Verdict **pass**. No open defects were observed in the sampled decoder, controls, CLI reports or replay artifacts exercised.

## Observations

- The real synth entry executed three forward detents then one back. At periods 100, 200, 300, 400 µs respectively, observed edges were +8, 0, −4, 0 while prescribed truth stayed +8. At 200 µs it flagged eight diagonals. At 400 µs it reported four collapses, no diagonals, and the first discrepancy at exactly 400 µs. The trace export, when passed to capture, yielded reference +8 and observed zero. Physical truth was null. These numbers distinguish a credible-looking idle poll stream from the motion schedule.
- Used an independently generated 201-snapshot capture beginning in state 10, with irregular spacings and arbitrary repeats, reversals and diagonals (seed 61907). A separately written explicit directed-pair decoder and independent held-level lookup agreed with three nonzero-phase schedules. At periods 13/21/34 µs and phase 5 µs, the expected and reported sample counts were 156/97/61, edges −1/−1/−7 and diagonal counts 31/31/16. The supplied author verifier separately reports five passing tests.
- A 00 → 11 diagonal followed by an adjacent step and reversal reanchored with zero net count. Phase 2 moves the last poll from 30 to 32 µs, consistent with the documented terminal hold. At resolution 2, −3 edges give −1 whole detent and −1 residual edge. A single 10 µs forward edge with a 2 µs rebound gave observed/truth pairs of (1,1), (0,1), (1,1) at 10,12,14 µs. The first transient truth mismatch was at 12 µs even though the clean and bounced final counts match.
- A repeated timestamp, overlap of contact settling with the next edge, and phase equal to period each returned exit 2 with a descriptive message. No electrical bandwidth measurement, shaft-phase determination or hardware test is implied. The analyzer runs once per scheduled poll; the accompanying methods correctly describe sample-time and output scaling.
- The cited device and firmware references independently document the problem. QMK exposes encoder resolution and stable detent configuration; PJRC describes delayed observation causing incorrect counts; Wokwi shows the pin order reverses with direction and recommends interrupts for slow polling. A keyboard firmware developer can use the exported short trajectory to isolate the first ambiguous sample. The project does not establish demand for this exact implementation. [QMK](https://docs.qmk.fm/features/encoders) · [PJRC](https://www.pjrc.com/teensy/td_libs_Encoder.html) · [Wokwi](https://docs.wokwi.com/parts/wokwi-ky-040)

## Reproduction

Linux 6.18.64 x86_64, CPython 3.12.14, standard library. Checked the immutable git archive at the commit above.

```sh
cd /tmp/reviewstudio-0d07325/projects/detentbench--3b56c536--p14
python -B verify.py
python -B /workspace/scratch/reviews/P14/review_studio/probe.py
```

probe.py contains the exact capture data, oracle, CLI arguments and output assertions. probe.txt contains the original raw console observations; verifier.txt contains all five test outcomes. Outputs were generated in temporary directories. The array of per-period reports was checked independently of the project's own test oracle.
