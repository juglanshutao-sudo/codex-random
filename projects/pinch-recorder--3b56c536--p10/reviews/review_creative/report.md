# P10 · Pinch Recorder

Independent reviewer `/root/review_creative` · Project `20261201-3b56c536-P10` · commit `f9f1ce7e8a79fec66586604dd17ba6ad17a8c7a0` · **CHANGES REQUIRED. One medium finding.**

## Output bundle failure

**Medium, reproducible.** A failed export into an existing directory can pair a proof of one recording with a sector ledger for another. I first exported an independent 23 Hz fixture. I then used a directory at the reserved `report.json` output name to trigger a real write failure and requested the reference recording in that same destination. The command returned 2 with “Is a directory”. The existing SVG had already been replaced with the new recording's proof. The CSV still represented my original fixture. This compromises the very data a user needs to verify a print. Reject conflicts before replacing an existing output. Make the three related outputs one consistent publication, including failures after the initial preflight. Add a regression asserting old bytes survive the forced failure.

## Numerical and visual results

I viewed the reference PNG before its source or brief and recorded impressions in `blind.md`. The opposing radial strips show a signed gap at matched display scale. A print reader can identify the precise source windows, fixed overlap, adaptive clearance and trade-off in radial travel. The pitch plot supports a time profile; individual numerical values live in the JSON.

I regenerated the demo's three outputs byte-for-byte and independently decoded the WAV. For every exported row I re-derived the exact rational sector/time interval, enumerated all intersecting held sample frames and measured both peaks. I compared the exported lands against two separately projected radii at the shared endpoints. Across 1,301 rows the maximum discrepancy was 4.13 × 10⁻¹³ µm. Fixed layout reached −14.91937 µm in turns 15/16, sector 62 (305–310°), and had 15 overlaps. Adaptive layout had no overlaps and spent 1,262.555 µm compared with 1,410.255 µm fixed.

My second recording had 144 frames at 23 Hz, sparse near-full-scale impulses, 101/3 rpm, eleven angular sectors, maximum adaptive pitch 68 µm and 100 µm radial budget. All 28 paired intervals, including the clipped final turn, matched the independent oracle. Both policies had 12 below-target cells. The program reported the two band overruns as 160.0 and 138.9 µm. RPM 201 returned a clear range error. The shipped verifier passed its own analytic, stereo, bit-depth, impulse and infeasible-target fixtures.

## Reproduction

Linux, CPython 3.12.14. The CLI uses the standard library. The immutable tree was extracted with `git -C /workspace/20261201-3b56c536 archive f9f1ce7e8a79fec66586604dd17ba6ad17a8c7a0 projects/domino-scorebook--3b56c536--p09 projects/pinch-recorder--3b56c536--p10 projects/salt-negative--3b56c536--p11 _lab/batches/20261201-3b56c536/briefs | tar -x -C /tmp/creative-audit-96` after creating that directory.

```sh
cd /tmp/creative-audit-96/projects/pinch-recorder--3b56c536--p10
python3 -B verify.py
python3 /workspace/scratch/reviews/P10/review_creative/check.py
```

The sibling files `independent.txt` and `verifier.txt` contain raw output; `check.py` contains the exact PCM fixture, calculations and forced write conflict.

## Demand and source boundaries

A musician can now locate exactly which two passage windows compete for space and compare control settings in a print. The cited demand is a professional inspection workflow. This review did not establish artist uptake, machine performance or actual disc cuttability.

- Neptune's studio guide describes the pitch/depth control and inspection of land and overcuts. [Neptune Mastering](https://neptunemastering.com/process-cutting-lacquers/)
- The manufacturer lists a groove microscope and excursion and velocity displays. These support inspection as an existing workflow. [TDR SimuLathe CUT](https://www.tokyodawn.net/tdr-simulathe-cut/)
- Haynes and Brennan describe the advance signal, delayed program and amplitude-dependent spacing. Direct PDF retrieval returned 403. The search index supplied the actual article page 50 and the issue contents independently confirmed the authors and title. [A New Digital Delay System](https://www.worldradiohistory.com/Archive-All-Audio/Archive-DB-Magazine/70s/DB-1979-11.pdf#page=50)

The model certifies an adjacent, same-angle, discrete radial envelope for mono PCM and its declared displacement scale. It does not provide evidence of real groove contact or a cutter controller.
