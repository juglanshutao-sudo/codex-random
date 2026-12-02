# 潮痕三联 · TIDEMARKS

A silent 72-second computational film and a three-print edition. Two mineral colours learn to share a current: **separation → exchange → afterimage**.

**V1 complete and media-verified; independent review pending.** This is a category A artwork, not a scientific novelty claim. All fluid state and original artwork are generated locally from the included score. The project does not require a browser, network service, account or API key.

## Experience the work

- [Full film — 72 s, 1920×1080, 24 fps, silent](outputs/master/tidemarks.mp4)
- [Cross-chapter contact sheet](outputs/master/chapter-contact-sheet.png)
- [Three-print edition preview](outputs/master/print-triptych-preview.png)
- [Print I · Separation](outputs/master/prints/01-separation.png)
- [Print II · Exchange](outputs/master/prints/02-exchange.png)
- [Print III · Afterimage](outputs/master/prints/03-afterimage.png)

Each print is 4200×2800 pixels with 300 dpi metadata (35.56×23.71 cm at that nominal density). The artwork plate is exported at 3840×2160 pixels within a quiet paper margin. The numerical dye grid is 960×540 and the velocity grid 320×180: a large export is not a claim of native 4K simulation detail or a physically inspected print proof.

The first movement places blue-green and iron-ochre on opposite sides of an impermeable vertical gate. Eight opening events start at 24 seconds. Continued rotation makes the colours exchange position and fold into one band. Dye injection ends at 43 seconds, external forcing at 45; the final movement carries only their shared momentum and pigment.

## Run from a clean checkout

Requires Python 3.11+ (tested on 3.12.16), NumPy, SciPy, Pillow, and FFmpeg/ffprobe with `libx264`. Noto Serif CJK is required for the Chinese captions; DejaVu Sans is used for secondary labels. Install these fonts for matching typography. Latin fallback is available, but it is not a guarantee of CJK glyph coverage.

```bash
cd vorticity-triptych--d5305138--p16
python3 -m pip install -r requirements.txt
python3 -m unittest discover -s tests -v
python3 -m tidal probe
python3 -m tidal render --recipe recipes/tidal-seam.json --output outputs/master
python3 -m tidal verify-media --output outputs/master
```

Rendering now closes six independently decodable 12-second segments and atomically saves a state at each boundary. Repeating the same render command reuses checksum-matching segments. In runtimes with execution limits, use `--segment-budget 2` and repeat until the command reports all 1728 frames; this budgets computation without shortening the final movie. An exact existing boundary state can be supplied through `--recover-state PATH`. A completed movie with a matching checksum is reused; for an independent full rebuild select a new output directory such as `outputs/scratch/rebuild`. See [the recovery record](docs/render-recovery.md). After successful full-media verification, duplicate segment MP4 files were removed from this edition; their original reports, traces and all six numerical checkpoints remain. The final movie is unchanged. A rebuild into a new directory regenerates the segments.

For a lighter **complete 72-second** render, add `--preview`. It uses a 128×72 velocity field, 256×144 dye and 960×540 video. It retains the score and duration; numerical resolution changes the detailed trajectories, so it is an explicit preview rather than a byte-identical master.

```bash
python3 -m tidal render --preview --output outputs/scratch/preview
python3 -m tidal directions --output outputs/directions
python3 -m tidal make-score --seed 1139 --output recipes/tidal-seam.json
```

`python3 -m tidal --help` lists all commands. Invalid recipe schemas, negative resume lengths, missing inputs and incompatible checkpoints fail visibly with a nonzero status.

## Edit the composition

The JSON score is the complete authorial input: seed, chapter intervals, emitter positions/orbits/rates, force envelopes, gate apertures and material parameters. An emitter deposits one of two passive concentrations. A force adds acceleration to the current velocity; it never specifies a desired image or replaces the evolved velocity field. Changing a force or aperture genuinely changes the fluid evolution.

The seed controls the reproducible phase offset and fixed paper texture. The default score is an original authored composition, not a randomly selected “good seed.” [Four spatial studies](outputs/directions/four-directions.png) and a [timing comparison](evidence/timing-study/comparison.png) document the actual selection. Their images are rendered numerical studies, not browser screenshots.

## Resume a real state

Chapter checkpoints contain full horizontal and vertical velocity, pressure, both dye fields, frame index, aperture state, numerical version, recipe/configuration, and checksums. They are not screenshots or seed-only restart markers.

```bash
python3 -m tidal resume \
  --checkpoint outputs/master/checkpoints/frame-0576.npz \
  --frames 24 \
  --output outputs/scratch/resumed-0600.npz
```

The output prints the resulting state hash. Tests compare uninterrupted and resumed state arrays, including a checkpoint just before the gate changes from two disconnected fluid components into one. Replay is measured byte-for-byte in the recorded environment. Different numerical-library versions or processor implementations are not promised to yield identical floating-point bytes.

A checkpoint at frame N represents the state after N steps; its caption time is N/24 seconds. The film contains 1728 such end-of-step states. The first displayed state is 1/24 second and the last is 72 seconds; encoded duration is exactly 72 seconds.

## What is actually simulated

The solver stores velocity on a MAC staggered grid, pressure at cell centres, and passive dye on a finer grid. Each substep:

1. Backtraces the velocity through itself with RK2 semi-Lagrangian advection.
2. Applies explicit viscosity and scheduled external forces with drag.
3. Zeros closed faces, solves the component-wise gauged pressure Poisson system, and subtracts the matching pressure gradient.
4. Transports dye with a bounded MacCormack correction, adds scheduled pigment and applies declared scalar decay.

Impermeable box walls and obstacles have zero normal flux. Tangential slip is allowed. The gate changes its grid mask at declared frames; newly exposed cells start empty. This is an abstract opening, without rigid-body motion or displaced-fluid momentum. The model has no free surface, 3D volume, chemical pigment transport or calibrated real-world viscosity. Semi-Lagrangian dye transport is not exactly mass conservative.

The render maps the two concentrations to optical absorption on warm paper. Fixed grain and gradient-derived edge/relief effects are artistic display operations. They do not feed back into the solver and do not stand in for simulated velocity.

## Evidence and status

Measured master: 72.000000 s, 1920×1080, 24 fps, 1728 decoded frames, 7,760,914 bytes, and no audio stream. FFmpeg decoded every frame with `-xerror`, exit 0 and empty error output. Seven semantic tests pass. Master projected divergence L∞ peaks at 1.318117490156645e-11; closed-face normal velocity remains zero in every recorded frame. See the raw reports below for the scope and commands.

- [Frozen design and V0 protocol](docs/design.md)
- [Seven semantic tests and actual output](evidence/v0-core-tests.txt)
- [Full-duration V0 numerical probe](evidence/v0-probe.json)
- [Master simulation trace, one row per frame](outputs/master/simulation.csv)
- [Master render report](outputs/master/render-report.json)
- [ffprobe and complete decode evidence](outputs/master/media-verification.json)
- [Primary-source reading record](docs/sources.md)
- [Visual and timing decisions](docs/visual-decisions.md)
- [Iteration history](docs/iterations.md)
- [Independent review status](docs/reviews/README.md)
- [Owner report and actual visual inspection](docs/owner-report.md)
- [Delivery manifest and SHA-256 hashes](evidence/artifact-manifest.json)
- [Retained and excluded artifacts](evidence/artifact-retention.json)

Numerical checks establish their stated properties only. A full decode establishes that all encoded frames are decodable, not that an observer played the film or approved its art. The owner inspects actual extracted frames and print files; independent artistic review remains a separate gate.

## References and authorship

[Mark J. Harris, GPU Gems 38](https://developer.nvidia.com/gpugems/gpugems/part-vi-beyond-triangles/chapter-38-fast-fluid-dynamics-simulation-gpu) informed the fluid pipeline; [David Li, Fluid Paint](https://github.com/dli/paint) informed the continuity of local pigment gestures; [Memo Akten, Simple Harmonic Motion](https://memo.tv/projects/2019/shm/) informed the development of repeated motifs over time. The linked [reading record](docs/sources.md) distinguishes text/source reading from unperformed interactive visits or video playback. No external image, music, video or solver source is bundled.

Original solver implementation, score, artwork and documentation: this project, 2026. Third-party dependencies retain their own licenses: NumPy and SciPy (BSD), Pillow (HPND-style), FFmpeg (build-dependent LGPL/GPL), and installed fonts (their respective licenses).
