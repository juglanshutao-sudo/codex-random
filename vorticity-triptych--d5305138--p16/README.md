# 潮痕三联 · TIDEMARKS

A silent 72-second computational film and a three-print edition. Two mineral colours learn to share a current: **separation → exchange → afterimage**.

**V3 is implemented, fully rendered and owner-verified; independent recheck is pending.** The original V1 edition remains intact. V2 repairs the independently observed checkpoint-aperture defect. V3 adds genuine conservative pigment transport, a complete matched film and an independent mass ledger. This is an original artwork and a transparent material comparison, without a numerical novelty claim.

## Experience the work

| Edition | Film | Images |
| --- | --- | --- |
| Preferred V3 material | [Conservative film, 72 seconds](outputs/v3/tidemarks-conservative.mp4) | [Three prints](outputs/v3/conservative-print-preview.png) · [Encoded contact sheet](outputs/v3/conservative-contact-sheet.png) |
| Same-flow comparison | [MacCormack / FCT, 72 seconds](outputs/v3/transport-comparison.mp4) | [Matched 20/42/63-second plates](outputs/v3/matched-print-sheet.png) · [Mass curve](outputs/v3/mass-balance.png) |
| Original V1, preserved | [Original film, 72 seconds](outputs/master/tidemarks.mp4) | [Original prints](outputs/master/print-triptych-preview.png) · [Original contact sheet](outputs/master/chapter-contact-sheet.png) |

The new print files are [I · Separation](outputs/v3/prints/01-separation.png), [II · Exchange](outputs/v3/prints/02-exchange.png), and [III · Afterimage](outputs/v3/prints/03-afterimage.png). Each is 4200×2800 pixels with nominal 300 dpi metadata, including a 3840×2160 artwork plate within paper margins. The numerical grids are 320×180 for velocity and 960×540 for dye. Export size does not imply native 4K simulation detail or a physical print proof.

The gate initially separates blue-green and iron-ochre. Eight opening events begin at 24 seconds. Continued rotation brings the colours into a shared band and exchanges their positions. Dye injection ends at 43 seconds, external forcing at 45; the final movement carries their remaining momentum and pigment. The V3 owner prefers its calmer late contour while accepting softer internal lines. The [results and actual image observations](docs/transport-v3-results.md) preserve that tradeoff.

## First run from a clean checkout

Requires Python 3.11+ (tested with 3.12.16), NumPy, SciPy, Pillow, Matplotlib, and FFmpeg/ffprobe with `libx264`. Install Noto Serif CJK and DejaVu Sans for the recorded captions. A fallback font is available but does not promise Chinese glyph coverage. No browser, online service, API key or account is needed.

```bash
cd vorticity-triptych--d5305138--p16
python3 -m pip install -r requirements.txt
python3 tools/checkpoint_parts.py restore
python3 -m tidal verify-comparison --output outputs/v3
python3 -m unittest discover -s tests -v
python3 tools/release_manifest.py verify
```

**The restore command is required before using the delivered V3 checkpoints.** The repository stores all six exact NPZ byte streams as 18 lossless parts and six manifests. Raw `pair-*.npz` files are reconstructable local caches. This avoids the observed 16 MiB upload request limit without recompressing or changing an array. Restore verifies every part and whole-file hash and refuses conflicting existing files. See [checkpoint transport](docs/checkpoint-transport.md).

The verification command counts and fully decodes both complete movies, checks prints and 3456 ledger rows, and regenerates encoded-frame previews. It does not replay the film in a player. The owner also [tested a temporary copy reconstructed solely from actual Git-index blobs](evidence/v3/tracked-only-verification.json): it began with zero raw pair NPZ files, restored all six, strictly loaded their states and ran the complete media check.

## Rebuild the entire comparison

```bash
python3 -m tidal compare-transport \
  --study recipes/transport-study-v3.json \
  --recipe recipes/tidal-seam.json \
  --output outputs/scratch/rebuild-v3 \
  --segment-budget 1
```

Repeat the identical command until all **1728 frames** finish. A budget closes one genuine 12-second segment of each movie and returns `render_pending`; it does not create a shortened final work. Each closed segment has a checksum-bound pair checkpoint and completion record. On runtimes with short execution sessions, keep the active foreground session and its session ID. The recorded [driver handoff and recovery history](docs/v3-render-handoff.md) explains the actual environment behavior.

Without `--segment-budget`, the command runs the complete trajectory. A matching finished output is reused after movie hash checks. The delivered edition prunes duplicate segment MP4 files after verifying the two final movies; all segment JSON/CSV/logs and full state bytes remain. Rebuild in a **fresh output directory** to regenerate segments. Do not overwrite historical `outputs/master` with the current implementation.

For a lighter complete original-style preview, preserving the 72-second score at reduced resolution:

```bash
python3 -m tidal render --preview --output outputs/scratch/preview
python3 -m tidal transport-probe --output outputs/scratch/analytic-translation
```

## Save, reopen and edit

The pair checkpoint contains shared horizontal/vertical velocity and pressure, both full dye arrays, exact score/study, frame, gate state, cumulative source/sink ledger, work counters, timings and the chained flow identity. It is a complete state, not a seed-only restart.

```bash
python3 tools/checkpoint_parts.py restore
python3 -m tidal resume-pair \
  --checkpoint outputs/v3/checkpoints/pair-0576.npz \
  --frames 24 \
  --output outputs/scratch/resumed-pair-0600.npz
```

For the preserved original scalar method:

```bash
python3 -m tidal resume \
  --checkpoint outputs/master/checkpoints/frame-0576.npz \
  --frames 24 \
  --output outputs/scratch/resumed-original-0600.npz
```

Frame N is the state after N steps: its active gate event is determined at step N−1. New format `tidal-checkpoint-2` binds geometry, score, numerical configuration and all array bytes. Legitimate old V1 and V2 envelopes migrate explicitly; a damaged aperture is rejected rather than corrected silently. [V2 evidence](docs/checkpoint-v2.md) includes a real full-resolution 576→864 replay equal to the original arrays.

Copy `recipes/transport-study-v3.json`, edit `nx`, `ny`, `dye_scale` or `transport_cfl`, and select a new output directory. Both methods receive the same resolution and time settings. To change emitters, force envelopes, material parameters or gate timing, copy the scene recipe and update the copied study's `score_sha256` with `tidal.score.score_hash`. The score mismatch check prevents an edited composition from being mislabeled the frozen experiment. [Implementation and parameter instructions](docs/transport-v3-implementation.md) include the public commands; a real edited-study CLI run is recorded in [evidence](evidence/v3/edited-study-cli-result.json).

Physical array replay is byte-exact in the recorded numerical environment. Measured wall-clock timings vary, so the complete pair envelope includes timing observations separately from `physical_sha256`. Different numerical-library versions or processors are not promised identical floating-point bytes.

## What is simulated and what changed

The MAC solver evolves velocity through itself with RK2 semi-Lagrangian advection, explicit viscosity, external forces and drag. It zeroes solid faces, solves a component-wise gauged pressure Poisson system and subtracts the matching gradient. Box walls and the gate have zero normal flux; tangential slip is allowed. Opening the abstract gate adds empty fluid cells without a rigid-body displacement model.

V3 advances this flow once and supplies the same face arrays, fine-grid reconstruction, source arrays and model timesteps to two scalar methods:

- **Control:** existing bounded MacCormack backtrace/correction.
- **Treatment:** finite-volume shared face fluxes, MC-limited reconstruction, multidimensional gain/loss flux correction and SSP RK2. Extra scalar substeps enforce the outgoing-sum CFL limit of 0.8. There is no mass renormalization or transport clipping.

Both V3 dyes are float64 and use the same normal-linear, tangential-constant RT0 reconstruction. Original V1 dye used float32 and bilinear tangential interpolation. The V3 control is therefore an algorithm comparison with common precision/interpolation, not byte-identical V1 dye. Shared u/v/p do match original V1 at all six saved boundaries.

Sources and prescribed decay are applied once per shared flow substep. Source saturation and geometry removal have separate sink accounts; both are zero in the frozen primary run. Expected mass is advanced from the initial zero state and declared source/sink recurrence, never reset to measured mass. RT0 tangential discontinuities, finite scalar resolution and limiter diffusion remain visible limitations. Optical absorption, fixed paper grain and relief are display operations, not replacement fluid dynamics.

## Measured outcome

| Complete 72-second comparison | MacCormack control | Conservative FCT |
| --- | ---: | ---: |
| Maximum absolute total mass residual / cumulative deposited mass | 0.0451426（4.5143%） | 5.0242×10⁻¹⁵ |
| Final signed mass residual | +0.0072465355 | −3.1225×10⁻¹⁶ |
| Final measured scalar mass | 0.0809018562 | 0.0736553207 |
| Transport wall time, this run | 600.09 s | 1684.59 s |
| Scalar subcycles | 2021 | 5300 |

Both received total deposited mass 0.1680064396; the expected final mass after prescribed decay was 0.0736553207. The 4.5143% denominator is **cumulative deposited mass**, not final remaining mass. This control accumulated a net numerical addition. FCT cost 2.807× the measured scalar transport wall time and lowered several peak/variation measures. Conservation does not establish greater sharpness or universal visual superiority. [Full results](docs/transport-v3-results.md), [raw ledger](outputs/v3/mass-ledger.csv), [render report](outputs/v3/comparison-report.json), and [verification](outputs/v3/verification.json) expose the details.

Both final movies are 1920×1080, 24 fps, 72.000000 seconds, 1728 decoded frames and silent. Each full decode exited 0 with no error output. Seventeen semantic tests pass in the [final run](evidence/v3/all-tests-final.txt). At the once-per-second fine-grid probes, the observed divergence maximum is 1.13443×10⁻¹¹; outgoing-sum scalar CFL reaches 0.79982795. The ledger separately records projected coarse-grid divergence every displayed frame. Numerical checks establish those properties; encoded-frame inspection establishes only the viewed images. Real-time viewing and independent aesthetic judgment remain separate.

## Evidence, authorship and review

- [Frozen original design](docs/design.md), [four different visual directions](outputs/directions/four-directions.png), [actual timing selection](docs/visual-decisions.md).
- [Frozen V3 protocol and primary numerical reading](docs/transport-v3-protocol.md), [protocol freeze record](evidence/v3/protocol-freeze.json).
- [V2 real red/green and migration](docs/checkpoint-v2.md), [paired CLI replay](evidence/v3/public-pair-replay.json), [final history/source invariants](evidence/v3/final-invariants.json).
- [Actual owner image inspection](evidence/v3/owner-inspection.json), [owner report](docs/owner-report.md), [iteration history](docs/iterations.md).
- [Original independent review](docs/reviews/creative-v1.md): **P16-CR-001 remains corrected by owner / pending independent recheck.** The owner has not edited or closed the finding.
- [Stable V3 payload manifest](evidence/v3/release-payload.json), [scope](docs/manifest-scope.md), [retention record](evidence/v3/artifact-retention.json). The old `evidence/artifact-manifest.json` is explicitly a historical V1 snapshot. Mutable bookkeeping and reviewer documents are excluded from the V3 payload; the publisher's final Git tree binds the complete repository version.

Original references actually read: [Mark J. Harris, GPU Gems 38](https://developer.nvidia.com/gpugems/gpugems/part-vi-beyond-triangles/chapter-38-fast-fluid-dynamics-simulation-gpu), [David Li, Fluid Paint source](https://github.com/dli/paint), and [Memo Akten, Simple Harmonic Motion](https://memo.tv/projects/2019/shm/). The [reading record](docs/sources.md) distinguishes text/source reading from unperformed interaction or playback. V3 adds primary Zalesak, Gottlieb/Shu and official Clawpack references in its frozen protocol. No outside images, video, music, paper figures or solver source are bundled.

Original implementation, score and artwork: this project, 2026. Checkpoint transport packaging and its eight-case verification were contributed by the root agent and accepted through actual owner restoration checks; that is environment adaptation, not a new numerical result. Dependencies and fonts retain their own licenses.
