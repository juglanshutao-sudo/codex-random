# 潮痕三联 — design contract

Owner `/root/p16`; project `20261202-d5305138-P16`; category A; no research quota claim.

## Intended experience

A silent 72-second continuous computational film: **Separation 0–24 s → Exchange 24–48 s → Afterimage 48–72 s**. Blue-green and iron-ochre pigment begin on opposite sides of a closed gate. The gate opens; opposing eddies exchange material. The sources cease and the residual pigment and momentum continue. Three high-resolution, individually composed prints come from the same continuous state, not unrelated formulas. The art is the primary deliverable; numerical correctness does not confer artistic approval.

## Four real visual directions to prototype

1. **Tidal seam / 裂隙** — warm paper, two off-centre colour masses, thin pale vertical negative-space gate, a late S-shaped exchange. Very quiet margins, opaque mineral pigment with density-derived edges. Selected working direction, subject to actual prototype inspection.
2. **Ink curtain / 墨帘** — diagonal black sheets on white, compressed tall ribbons with a diagonal baffle, violent shear as a graphic interruption. Strongest print contrast but less legible identity of two exchanging fluids.
3. **Reef orbit / 围礁** — radial sources surrounding a central circular void; annular composition and concentric material ridges. Continuous motion reads as orbital recurrence, weakening the required passage from separation to exchange.
4. **Night channels / 夜航** — dark ground, three low horizontal light bands, narrow sluices and lateral pulses. Wide cinematic breathing room, but luminous material risks a generic screensaver character.

The prototypes must differ in geometry, source positions and forcing, not just palette. Preserve one comparison sheet and the selection reasoning. Do not claim independent art review until another agent actually observes the outputs.

## Numerical architecture and honest limits

World domain is a closed rectangle of aspect 16:9. Horizontal/vertical velocity lives on a staggered MAC grid, pressure at cell centres. A frame performs RK2 semi-Lagrangian **velocity self-advection**, viscosity, event forces, solid-face zeroing, sparse Poisson pressure projection, then bounded MacCormack passive dye advection. The gradient and divergence are a matched pair. Every disconnected fluid component receives a pressure gauge. A scheduled aperture changes the solid mask; newly exposed cells start without pigment. This is an abstract opening boundary, not a moving rigid body with displaced fluid. Closed walls and solids are impermeable; tangential slip is permitted. The fluid is 2D, constant-density, without a free surface, sediment chemistry or physical colour calibration.

Two dye concentrations are transported at a higher resolution than velocity. Pigment optical density, density gradients and fixed paper grain create the render. These are explicitly artistic material mappings. No prescribed next-frame velocity, precomputed streamlines, reaction–diffusion, or image warps replace the fluid state.

## Reproducibility and interfaces

- `python -m tidal make-score`: deterministic JSON recipe with seed, frame-indexed events and aperture schedule.
- `python -m tidal probe`: frozen semantic tests, projection/boundary/finiteness/replay evidence.
- `python -m tidal directions`: four low-resolution fluid prototypes and contact sheet.
- `python -m tidal render --recipe recipes/tidal-seam.json`: complete video streamed to FFmpeg, chapter checkpoints, print states, sampled frames, metrics.
- `python -m tidal resume --checkpoint ...`: verify score/config hash, resume state without reseeding.
- `python -m tidal verify-media`: ffprobe, complete decode, file hashes and image dimensions.

A checkpoint stores u, v, pressure, dyes, frame index, exact recipe text/hash and numerical version. It must be portable within the documented Python/NumPy/SciPy environment; byte-identical replay is promised only in the measured environment. Final media is deterministic given the same states and render settings, except encoder metadata/timestamps if a tool adds them.

## V0 frozen protocol, before production implementation

Budget: one small 48×27 projection experiment and two 48-frame replay trajectories, then a low-resolution full 72-second stability run before master rendering. Success criteria:

- Random face velocities with an internal obstacle: L2 divergence after projection < 1e-8 and < 1e-8 of the initial value; closed faces exactly zero.
- A pure gradient velocity field projects to numerical zero, independently of the manufactured potential's gauge.
- Opening a formerly disconnected barrier retains finite state and impermeable remaining faces.
- Same seed/event sequence yields identical arrays. Saving after frame 24 and resuming to frame 48 yields identical arrays to uninterrupted execution.
- Complete trajectory has finite u/v/p/dye, nonnegative bounded dye and recorded divergence/flux throughout.

First run the tests without the solver and retain the real import failure. No manufactured failure is inserted into implemented production code. A failed numerical criterion is repaired before production rendering. Master output target: 1920×1080, 24 fps, 72 s, H.264, no audio. Prints: 4200×2800 px, 300 dpi metadata, containing the actual simulated plate with margins and a small caption. No claim of physically printed proof.

## Acceptance and stages

V1 includes complete media, three prints, a cross-chapter sheet, the score and usable checkpoints, a standalone rebuild path, precise technical evidence and owner inspection of actual rendered images. V2 remains pending independent review. A useful V3 candidate is reducing numerical pigment diffusion without overshoot or improving the exchange's timing based on actual art review; do not add unrelated UI or ornamental features to manufacture a stage.
