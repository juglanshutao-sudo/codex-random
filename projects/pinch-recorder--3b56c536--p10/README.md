# Pinch Recorder / 唱纹纸样

Turn a short mono recording into two equal-scale paper proofs. A fixed-pitch spiral and a preview-driven adaptive spiral share the same recording, RPM, displacement scale and land target. The print marks the angular sectors with insufficient modeled land and enlarges the closest fixed-pitch sector beside its adaptive counterpart.

![Two ink spirals, a magnified sector and the pitch schedule from the original passage Graphite pulse](examples/proof.png)

## Make a proof

Run these commands from this directory. The offline CLI uses the Python 3.12 standard library on POSIX systems with directory locking. The bundled SVG and PNG open directly.

```sh
python3 pinch.py examples/graphite-pulse.wav --out my-proof
python3 pinch.py examples/graphite-pulse.wav --out loud-proof --rpm 100/3 --scale 86 --fixed 68 --pmin 42 --pmax 115 --target 14
python3 pinch.py examples/graphite-pulse.wav --out cue-proof --inspect-at 19.8 --neighbor next
python3 pinch.py --help
python3 -B verify.py
```

Choose a mono 8-, 16-, 24- or 32-bit integer PCM WAV. The displacement scale is in µm per full-scale sample. Increase it to model a stronger excursion. Tune minimum and maximum adaptive pitch with `--pmin` and `--pmax`. Set available radial travel using `--band` and the outer centerline radius with `--outer`. All lengths are in µm. The comparison always exports both policies. Each run stages four proof files, serializes concurrent writers and restores prior files if publication raises an error. Existing directories and symbolic links at output filenames are rejected. Unrelated files in the directory are preserved. A process killed mid-publish or a power failure can interrupt the sequence of file replacements.

* [Printable SVG](examples/proof/proof.svg) contains both annular envelopes, the weakest fixed sector, two radial cross-sections, the pitch history and a clearance ledger. It prints at 320 × 243 mm and scales to fit paper. Red marks index outer turns of deficient pairs. The enlarged strips have a common radial axis, with a vertical offset to show their edges.
* [Signed land microscope](examples/proof/microscope.svg) plots the exact simultaneous PCM clearance across the selected sector. The default selects the weakest fixed bound. Choose a time in seconds with `--inspect-at` and pair it with the previous or next turn using `--neighbor`. Automatic selection prefers the previous recorded neighbor, then the next. The overview print continues to identify the closest fixed sector across the entire recording.
* [Sector CSV](examples/proof/sectors.csv) contains one row per adjacent turn pair and angular interval. Inspect both source time windows, exclusive frame-stop indices, normalized peaks, half-widths, minimum center separations and certified lands. Turns and sectors start at zero in data files and one on the print.
* [Report JSON](examples/proof/report.json) contains the input digest, calibration, duration, start radii, per-turn pitch choices, radial travel, band shortfalls and counts of below-target and overlapping envelope cells. Its inspection object identifies the selected cue, both source windows, the frames at the lowest signed land and the certified sector bound. A sub-revolution file has an empty comparison and a null minimum.

## Read the sample

*Graphite pulse* is an original 25.410 s mono passage composed from quiet oscillation and seven damped tone clusters. Play [the actual PCM file](examples/graphite-pulse.wav) or regenerate it using `python3 examples/make_passage.py`. It has 152,460 frames at 6 kHz, a peak amplitude of 0.7084 FS and an RMS amplitude of 0.0924 FS. The demonstration uses a small abstract radial band so that each groove is visible on paper.

| Policy | Centerline travel | Worst radial land | Below 12 µm | Envelope overlaps |
|---|---:|---:|---:|---:|
| Fixed 74 µm | 1.410 mm | −14.9 µm | 27 / 1,301 | 15 |
| Adaptive 38–154 µm | 1.263 mm | 12.0 µm | 0 / 1,301 | 0 |

At 305–310° on turns 15 and 16, the recording has adjacent bursts around 19.8 and 21.1 seconds. A negative certified land means that the two conservative envelopes overlap. The magnitude describes a worst-case bound. Test data with separated peaks demonstrate a 29 µm difference between that bound and the minimum simultaneous signed-sample land. A different trial with sustained amplitude and a tight fixed pitch spends **334.4 µm adaptive versus 152.0 µm fixed** to satisfy the land target.

## Follow a source cue

At 19.8 s, select the next turn. The microscope pairs 19.796296–19.814815 s with 21.129630–21.148148 s. It evaluates signed PCM differences on all 112 simultaneous sample-held intervals. Fixed pitch reaches **−9.78 µm** and adaptive pitch reaches **+17.14 µm**. Both are 5.14 µm above their conservative sector bounds. The vertical guide locates the cue within its sector.

![Signed PCM land on both layouts at 19.8 seconds](examples/signed-cue.png)

For each source window the microscope merges both PCM sample clocks on exact integer ticks. It evaluates each piecewise-affine interval at both edges. An infimum at the excluded right endpoint is recorded as `left_limit_at_end`. The print retains the minimum and maximum within each of its 480 display columns. Numeric extrema are calculated before display aggregation.

## What the geometry certifies

A PCM sample holds its value from frame i to i + 1. One revolution lasts 60/RPM seconds. Fractional phase boundaries and their intersections with sample-held intervals are computed with rational arithmetic. Every sample contributing over positive duration enters each relevant sector's peak. A sample held across a boundary participates in both bins. The last turn stops at the exact recording end. A pair uses only its common angular window.

For peak magnitude A in an angular sector, the half-envelope is h = base half-width + scale × A. For pitch p[k] and turn-start radius R[k], the center radius at phase f is R[k] − f × p[k]. Adjacent centers at the same phase are separated by (1−f) × p[k] + f × p[k+1]. This affine function reaches its minimum at a sector endpoint. Subtracting the two peak half-envelopes gives a lower bound on radial land throughout the shared interval.

Adaptive preview assigns both incident turn pitches at least the sector demand h₁ + h₂ + target, clipped to the chosen pitch range. The maximum demand across a turn's incident sectors wins. A high peak can therefore widen a whole turn. Infeasible land targets and radial budgets produce measured deficits. Radial travel measures centerline motion including only the played part of the last turn. A groove envelope reaching the origin is outside this polar model and produces an error.

The model evaluates neighboring turns on common radii. Signed amplitude becomes displacement through the user's declared scale. A record-cutting chain also involves velocity, equalization, depth, stylus geometry, non-radial distances, mechanical limits and material behavior. The output is a scaled abstract print. Physical cuttability and playback require separate validation. Limits are 8,000,000 sample frames and 75,000 angular cells. Separate sector maxima and the shared maximum-demand pitch schedule can overestimate space.

## Why an artist would use it

A musician or print artist can change where loud passages land in consecutive turns, then see the corresponding radial cost and inspect which recording windows produced it. The instrument makes that editing decision printable and reproducible. Three precedents frame the comparison.

| Reference | Capability described by its source | What this study produces |
|---|---|---|
| [Neptune Mastering, lacquer process](https://neptunemastering.com/process-cutting-lacquers/) | An advance signal prepares pitch/depth controls. Radial band, pitch density and RPM affect side duration. | Offline full-passage preview sets pitch for each turn and exports radial travel and duration. |
| [Tokyo Dawn Labs, SimuLathe CUT](https://www.tokyodawn.net/tdr-simulathe-cut/) | Groove excursion, width and velocity displays, a virtual microscope, a navigable playhead and land heatmaps assist virtual inspection. | A source-time cue selects an adjacent turn. A second microscope plate compares signed PCM after mapping both clocks to common phase and gives the frames at the minimum. |
| [Haynes and Brennan, *db Magazine*, November 1979](https://www.worldradiohistory.com/Archive-All-Audio/Archive-DB-Magazine/70s/DB-1979-11.pdf#page=50) | The pitch servo receives a preview while the cutter receives a delayed program signal. Louder material needs additional lateral space. | A deterministic digital fixture exposes adjacent loud windows and the increase in pitch during those intervals. |

## Reproduce and inspect

The tested runtime was CPython 3.12.14 on Linux. No additional package is required for the CLI or verification. The preview was rasterized using Inkscape 1.4. Recreate it with `inkscape examples/proof/proof.svg --export-type=png --export-filename=examples/proof.png --export-width=1280`. Rasterize the signed-cue example by using the same Inkscape command with `cue-proof/microscope.svg`, `examples/signed-cue.png` and width 1200. The standard verifier regenerates and byte-compares both SVGs, JSON and CSV with their shipped examples. It checks sample decoding, corner cases and an independent radius/signed-PCM oracle. [V1 trials](evidence/v1-trials.json) · [Reader, writer and signed-extrema trials](evidence/v3-trials.json) · [Iterations](ITERATIONS.md).

Original code, composition, PCM, print and documentation are released under the [MIT License](LICENSE). The linked publications and product descriptions belong to their respective authors. Their names identify the research sources.
