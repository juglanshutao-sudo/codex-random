# Iteration history

## V0 — matched projection and genuine state replay (complete)

Goal: establish that this is a velocity/pressure solver with impermeable geometry and a resumable state, before investing in art rendering.

Changes: wrote the frozen protocol and independent semantic tests first; observed `ModuleNotFoundError` before implementation; implemented MAC velocity self-advection, explicit viscosity, external forces, component-wise gauged sparse pressure projection, bounded MacCormack dye transport and full NPZ checkpoints. Added a real gate-opening topology test and a recipe-controlled geometry check.

Verification: the original six semantic tests passed; V1 added input-validation coverage, so the retained latest `evidence/v0-core-tests.txt` contains seven passing tests. Random-field divergence L2 1890.915188 → 8.121894e-13, ratio 4.295219e-16. The final-score 1728-frame low-resolution run is finite throughout, has maximum projected divergence L∞ 1.066725e-13 and closed-face velocity exactly zero. Checkpoint continuation matches uninterrupted state, including across the aperture opening. All measurements are in the recorded environment, not universal accuracy guarantees.

Remaining issue: numerical success alone says nothing about temporal composition. Initial seam timing delayed exchange too much.

## V1 — complete film and three-print edition (complete; independent review pending)

Goal: turn the numerical system into a complete 72-second original work with coherent three-chapter development and standalone deliverables.

Changes: developed four different spatial/force/material organizations and actually opened their comparison; selected the mineral-colour seam. Compared two full-duration timing alternatives at 20/42/63 s. Chose co-rotation and an earlier pump handover so exchange happens during the second chapter. Added a direct FFmpeg encoder, three high-resolution prints, chapter checkpoints, per-frame metrics, source-reading record, CLI, error handling and a media verifier that extracts actual encoded frames for the contact sheet.

Verification completed: the actual master is 72.000000 s, 1920×1080 at 24 fps, 1728 decoded frames and no audio stream. FFmpeg full decode with `-xerror` exited 0 with no error text. All 1728 numerical rows are contiguous, closed-face velocity is zero, and projected divergence L∞ peaks at 1.318117490156645e-11. All three 4200×2800 print files, their complete-page preview, the actual encoded-frame contact sheet, first and last encoded frames, and the 40-second frame were opened. Seven semantic tests pass. The owner did not play the video or obtain independent aesthetic approval. Source reports and detailed observations are linked from `docs/owner-report.md`.

A real production interruption invalidated the first MP4 (ffprobe: missing moov atom; only the frame-576 state was durable). V1 was repaired with 12-second independently closed video segments, atomic checkpoints, state-chain checks and resumable execution budgets. The original checkpoint is used for exact prefix comparison and real continuation. See `docs/render-recovery.md`; this repair is not called an independent V2 review.

Recovered production is complete: the regenerated frame-576 state matched the preserved original checkpoint exactly, the next segment loaded that original checkpoint, and all six state hashes form a continuous chain. The final movie is 7,760,914 bytes. After full verification, only duplicate segment MP4s were pruned; all numerical checkpoints, segment reports and raw recovery evidence remain.

Remaining issue: independent aesthetic observation and any resulting V2 fixes. The chapter III contact-sheet frames change slowly by design; full viewing should judge whether that resting interval is successful.

## V2 — independent review and repair (pending)

No independent review has been signed. Root will bind a source version and assign an observer. Any visual or semantic findings will be recorded with actual fixes and independent rechecks.

## V3 — substantive deepening (proposed, not implemented)

A valuable next comparison is pigment transport quality: the current bounded MacCormack method is not exactly mass conservative and its fine ribbons soften under long advection. Freeze the same event score and compare against a conservative limited-flux dye transport, measuring source-adjusted mass balance, overshoot, edge width and rendering cost, then actually inspect matched frames. Only adopt it if it improves both material continuity and the artwork; numerical novelty alone is insufficient.

An alternate review-driven priority is refining the transition and final rest if an independent observer finds the three temporal roles indistinct. That must change the event choreography or material rendering and be re-rendered; editing titles or calling another check a new version does not count.
