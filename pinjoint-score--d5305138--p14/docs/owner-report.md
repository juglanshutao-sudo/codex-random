# P14 owner report — V1 implementation, review pending

Project: `20261202-d5305138-P14`, directory `pinjoint-score--d5305138--p14/`, owner `/root/p14`. Date: 2026-12-02. No Git commands, shared-file edits or subagent assignments were performed by this owner. Root is responsible for immutable review versions and remote saving. The original work path was restored by root after an environment replacement before implementation began.

## What is usable

A standalone Python package / CLI with readable JSON motion scores and a complete creation loop: initialize one of three original shorts; inspect tracks; add/replace/delete end-goal, root and rotation keys; edit curves, contact intervals, joint bounds, rig dimensions and stage; solve; inspect honest residuals; export a range; reopen the exact recipe/settings and reproduce it.

Production source:

- `pinjoint/score.py`: schema validation, curve interpolation, contacts, persistence and editing.
- `pinjoint/ik.py`: bounded CCD, exact two-link candidate seeding and joint/root contact reconciliation with SLSQP and bounded residual fallback.
- `pinjoint/engine.py`: frame evaluation, request/actual separation, prefix solving for range identity.
- `pinjoint/render.py`: shared SVG/Pillow scene graph, rigid cutout pieces, pin joints, composition and diagnostic overlay.
- `pinjoint/export.py`: transactional export, ZIP SVG frames, raster/GIF/video, hashes, saved recipes/settings and actual FFmpeg decode.
- `pinjoint/audit.py`: independent geometry from serialized points and source contact intervals, without importing solver code.
- `pinjoint/templates.py`, `cli.py`, `__main__.py`: original authored scores and user workflow.
- `README.md`, `requirements.txt`, `pyproject.toml`, `LICENSE`, `project.json`: complete operation and packaging material.

The project is an animation authoring tool, not the P04 speed-control study. It does not claim a new inverse-kinematics algorithm. Geometry, scores and generated art are original; no copied tutorial art or source code.

## References actually read before V0

Exact source URLs and scope are in `docs/design.md`: Blender official IK / Grease Pencil armature documentation (official indexed text; direct 4.3 fetch returned 402), author-hosted full FABRIK paper including Algorithm 1 and constraint/multiple-chain discussion, and Synfig's official fixed-joint / skeleton tutorials. These provide direct workflow evidence for target-driven posing and pivot-aligned cutout parts. They do not establish market demand or hands-on compatibility. Designer `SKILL.md` and design methodology were actually read, four visual directions compared, and cut-paper theatre selected.

## Actual execution and results

Run from this project directory:

```bash
python3 tests/v0_probe.py
python3 -m unittest discover -s tests -p 'test_*.py' -v
python3 tools/workflow_demo.py
python3 tools/build_examples.py
python3 -m pip wheel --no-deps --no-build-isolation --wheel-dir /tmp/pinjoint-p14-wheel .
```

- **V0 failure observed:** `tests/v0_probe.py` is retained and reproducible. Rejected translate-then-snap baseline exits 1; one nominal unit calf becomes 1.6124515496597098. `evidence/v0-naive-contact.txt` holds the actual traceback.
- **Production tests:** 13 meaningful tests pass. Covered known two-link solution, impossible root request with fixed pin, true unreachable residual, angle limits, nontrivial three-link CCD, range/full identity, root-first slip, contradictory contacts, invalid values/overlaps, actual CLI persistence, deterministic recipe replay, and a tampered-position/contact audit. Raw output: `evidence/tests-v1.txt`.
- **Real CLI authoring:** `tools/workflow_demo.py` creates a draft, inserts a new hand key, changes curve/material/background/title, exports 1–3 seconds (48 frames), reopens and reexports. `poses.json` and representative SVG are byte-identical; original score remains unchanged. Invalid time, deleting time-zero root key, and overwriting an arbitrary directory return exit 2. Exact command records: `evidence/workflow-v1.json`.
- **Packaging:** actual wheel built successfully; `evidence/package-build-v1.txt` records the build. No external service, paid capability, GUI or browser was used.

### Original shorts — independently recomputed geometry

| Short | Frames | Maximum bone error | Maximum planted-foot error | Maximum joint displacement/frame | Unresolved endpoint samples |
|---|---:|---:|---:|---:|---:|
| Wave | 120 | 2.776e-16 | 5.757e-16 | 0.06149 | 0 |
| Bow | 120 | 3.331e-16 | 6.270e-16 | 0.04182 | 0 |
| Step | 144 | 3.331e-16 | 7.164e-16 | 0.05738 | 0 |

Units are the recipe's world units, sampled at 24 FPS. Length tolerance is 1e-8, contact tolerance 2e-4, angle tolerance 1e-6 degrees and authored continuity threshold 0.18 units/frame. The audit recomputes lengths/angles from positions, verifies source targets and attachment anchors, and derives locked contacts from the recipe. These results do not prove correctness for arbitrary scores.

First-pass authored wave/bow targets had small unresolved errors near extension/flexion. Initial audits and images are retained under `evidence/prototype/`; revised final target keys remove these errors. The diagnostic `examples/unreachable.json` intentionally reaches past the arm; its measured peak residual is 2.598214524233963, with rigid lengths and bounds preserved. Its continuity result can fail because the extreme authored key is intentionally abrupt; that is reported rather than suppressed.

### Media actually encoded and decoded

Each `outputs/{wave,bow,step}/` contains `recipe.json`, `poses.json`, `diagnostics.csv`, `audit.json`, `manifest.json`, complete SVG ZIP frames, representative SVG, contact sheet, GIF, MP4 and FFprobe metadata.

- MP4: H.264, yuv420p, 1000×720, 24/1 FPS. FFprobe counted **120 / 120 / 144 decoded frames**, with **5.000 / 5.000 / 6.000 s** duration.
- The exporter runs `ffmpeg -v error -i animation.mp4 -f null -` against each whole movie and stops on failure. It really ran for all three outputs.
- Decoded midpoint PNGs: `evidence/wave-decoded.png`, `bow-decoded.png`, `step-decoded.png`, extracted with FFmpeg.
- GIF: independently iterated all frames with Pillow. **120 / 120 / 144 frames**, **5000 / 5000 / 6000 ms**, **800×576**. Extracted middle frames are retained as `evidence/*-gif-decoded.png`.
- `evidence/build-results.json` records numerical audits and actual codec/GIF metadata; `evidence/build-v1.txt` records successful rebuilds. Export output size is about 13 MB total, including compressed SVG frame sequences.

## Actual visual self-observation

Opened three prototype contact sheets, then all three final contact sheets; opened all three decoded MP4 midpoint images, the decoded wave GIF midpoint, and the unreachable diagnostic render with `view_image`.

Observed: readable articulated silhouette, coherent cream/amber/blue paper stages, separate limb pieces rotating at visible pins, planted soles aligned to the stage, clear mid-swing foot lift in the step short, red offering prop attached to the right hand, no missing geometry or title clipping in the delivered 1000×720 movies. The silhouette palette intentionally lowers face detail; it reads as a shadow cutout. The bow's left forearm passes behind the torso due to explicit depth ordering. These are author observations, not independent visual approval or browser screenshots.

## Limits and outstanding work

1. **V2 pending independent review.** `docs/reviews/README.md` makes that explicit. No independent approval or remote SHA is invented.
2. **V3 not yet implemented in this checkpoint.** Proposed real improvement: reusable partial-gesture clips and contact-aware composition, with explicit track ownership, time remapping and landing/release discontinuity diagnostics. This closes a practical gap between isolated gestures and an authored multi-action performance.
3. Kinematic two-dimensional cutouts only: no physical balance, collision detection, inverse dynamics, skin deformation, audio or automatic locomotion. Joint constraints model art direction, not human biomechanical validity.
4. Bounded iterative solves report residual and contact conflict; a failed constrained solve is not a proof of global infeasibility. The root priority policy is explicit and both policies have meaningful tests.
5. No GUI is promised. Default frame labels are English for portable DejaVu font coverage. Custom Unicode text is accepted; CJK render output requires `PINJOINT_FONT` pointing to a suitable local font. SVG text depends on viewer fonts.
6. Long-duration/high-resolution GIF memory and throughput are not benchmarked; delivered examples are short clips. PNG and SVG outputs are deterministic here; H.264 bytes can vary with FFmpeg versions even when frame content is equivalent.

## Handoff

Review this source and the actual exported pose/media evidence. Root may checkpoint source before media if necessary. After independent findings, return specific reproduction steps for V2 fixes; then continue the substantive V3 composition work. No other project or shared index was modified.
