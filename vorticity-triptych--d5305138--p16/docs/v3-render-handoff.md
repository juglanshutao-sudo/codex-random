# P16 V3 durable render handoff — historical record

Owner `/root/p16`; project `vorticity-triptych--d5305138--p16`. This handoff exists to free the agent slot once root has started a foreground native session to continue the authorized complete experiment. It does not approve the artwork or close P16-CR-001. The original V1 72-second edition and all original checkpoints remain unchanged.

## Completed work before this handoff

- Actual V2 red → fix → green for the independent gap-metadata defect. New format binds gap, masks, all evolution configuration, exact score and array bytes; loading/saving rejects inconsistent closed faces and solid dye. Strict V1/V2 migration is explicit, never a silent gap correction.
- 17 tests pass on the transport-enabled implementation (`evidence/v3/all-tests-stage.txt`). Exact event-side saved states, original V1 compatibility, FCT zero-flow/closed-baffle mass/constant-field/positivity/CFL, new scalar replay and paired-ledger tampering are covered.
- Actual master V1 replay 576→864 matched all u/v/p/dye bytes (V2); final V3 default core 576→600 again matched the known original legacy hash. The historical 64-file scope remains byte-preserved.
- V3 protocol was frozen in `docs/transport-v3-protocol.md` and `evidence/v3/protocol-freeze.json` before implementing or running the new transport. Read primary Zalesak, Gottlieb/Shu and Clawpack documentation; specific reading recorded there.
- Conservative update is shared face flux, multidimensional flux correction and SSP RK2, with dynamic outgoing-sum CFL. There is no mass renormalization or transport clipping. Two float64 scalar fields use the same RT0 reconstruction of the same once-evolved velocity, sources and decay. Original V1 interpolation/precision remain separately preserved.
- Independent mass expectation, source/decay/saturation/geometry ledger, 72-second paired film and treatment film, exact pair states and public edit/resume/verification commands are implemented.
- Actual analytic translation at two resolutions is complete and its chart opened. It supports mass conservation and lower L1 error for FCT; FCT's peak is slightly lower, a retained negative result. See `evidence/v3/analytic-translation/`.
- Actual public `resume-pair` from primary frame 288 to 312 agrees byte-for-byte with direct continuation of all eight physical arrays; deterministic ledger fields and velocity chain agree. Corrupt pair aperture is rejected by zero-step CLI, exit 2, leaving existing destination bytes unchanged. See `evidence/v3/public-pair-replay.json`.
- An edited 48×27, dye-scale-2, CFL-0.4 study ran through the real CLI and completed exactly one 288-frame segment with `render_pending`, not a short “finished film.” Its partial media is ignored scratch; JSON results are retained. See `evidence/v3/edited-study-cli-result.json`.
- Actual first 12-second encoded comparison frame was opened (`evidence/v3/encoded-comparison-12s.png`): both panels, labels and captions are intact; source gestures look similar, FCT's peak is slightly lower. This is preliminary, not final cross-chapter inspection.

## Run and monitor

From this project directory:

```bash
python3 -m examples.finish_comparison_v3 --inspect-only
python3 -m examples.launch_comparison_v3
```

**The root agent must own the foreground exec session.** A detached Popen attempt returned PID/SID 3, but a subsequent invocation saw no driver status/log and that PID belonged to the new invocation. This executor does not provide a shared persistent PID view across invocations; the detached attempt is not represented as running. The exact termination cause was not observed. Evidence is preserved in `evidence/v3/native-launch.json` and `native-launch-observation.json`.

The corrected launcher simply execs the foreground driver. Root should run `python3 -m examples.finish_comparison_v3 > evidence/v3/root-driver.log 2>&1` in its own `exec_command` with project cwd, bash, login false and a short initial yield, then retain its own returned session ID. The driver holds an exclusive file lock to prevent duplicate runs. Root can poll that session and monitor `evidence/v3/driver-status.json`, `root-driver.log` and the current per-segment log named in the status JSON. Do not try another agent's session ID or another invocation's local PID as the sole process check.

`examples/finish_comparison_v3.py` repeatedly runs the unchanged public compare command with budget 1. Each call closes a genuine 12-second segment for each movie and saves an exact pair state. Cached segment checksums, source fingerprints, physical state chain and original V1 velocity/pressure equality are validated. If execution disappears, start the foreground driver again with the same frozen files in the active root session. A partial segment without its completion JSON is regenerated from the last complete pair. Neither the score nor frame count is shortened.

The driver finishes concat and invokes the real media verifier if needed. It checks both movies' actual ffprobe counts, every-frame decode result and current SHA-256, three print dimensions, 3456 per-frame/method rows, source binding and **each dye channel's** maximum mass residual. Its final status must be `completed_media_verified_owner_inspection_pending`, with `completed_frames: 1728`, and `evidence/v3/driver-completion.json` must exist. A failed process writes `status: failed` and points to real logs. A status file alone never replaces checking the referenced results.

## Required followup after the driver actually completes

1. Read `outputs/v3/comparison-report.json`, `verification.json`, `mass-ledger.csv` and `evidence/v3/driver-completion.json`; confirm current movie hashes and successful all-frame results for both 72-second movies. If any step failed, diagnose and resume without declaring completion.
2. Actually open `outputs/v3/conservative-contact-sheet.png`, `comparison-contact-sheet.png`, `matched-print-sheet.png`, `conservative-print-preview.png`, each full print in `outputs/v3/prints/`, actual first/last encoded frames, and a middle comparison frame. Also open `mass-balance.png`. Record what was observed and distinguish it from playback.
3. Interpret final mass residuals, per-channel errors, scalar work/cost, peaks and structural metrics at 20/42/63/72 s. Preserve negative findings. Select the final artistic treatment from actual frames: V1 may remain the preferred art edition even if the new method conserves mass.
4. Write final V3 results/owner report, update README, iteration history, package/project version and status. Leave the independent finding/review pending; do not edit the reviewer's reports.
5. Keep complete original V1 media/prints/checkpoints. Keep complete new movies, new three prints, encoded/contact previews, full paired checkpoints, frozen protocol, source and numerical/recovery raw evidence. After final verification, duplicate segment MP4s may be pruned with recorded hashes/bytes; the final movies must remain byte-identical and normal quality. Partial edited-study and corrupted-input files remain excluded in `outputs/scratch/`.
6. Create a final V3 payload manifest excluding `project.json`, README, owner/status/iteration/review documents and the manifest itself. Bind source, frozen protocol, reproducible scripts and actual data/media. Explain that the original `artifact-manifest.json` is a historical V1 snapshot; the root's final Git tree binds all bytes including mutable bookkeeping.
7. Send exact paths, measured sizes/hashes, substantive conclusions and remaining limits to root for immutable source binding and the original reviewer's independent recheck. Do not claim root's Git action or self-close P16-CR-001.

## Durable point at handoff preparation

576/1728 frames (24 seconds) are complete in two validated 12-second segments for both movies. The second direct render command exited 0 and reported `render_pending`; it is no longer running. Both saved boundary states exactly match original V1 u/v/p. The second segment wall time was approximately 555 seconds before close/verification; raw final timing is in its completion JSON. No completed V3 media claim is made.

## Root-owned session actually started

Root reported and actually polled its foreground native session **66439**, started at **2026-12-02 11:30:10 UTC**. Its log is `evidence/v3/root-driver-01.log`. Current driver run is `20261202T113010Z-3`, starting from 576 durable frames; its first remaining segment log is `evidence/v3/driver-runs/20261202T113010Z-3/segment-03.log`. The project owner does not attempt to poll another agent's session ID. Root owns monitoring and will follow up this same owner after real completion. No second driver should be launched while that session is running.

## Actual completion and owner followup

The root foreground driver completed with exit 0 at **2026-12-02 12:06:24 UTC**, producing all 1728 frames and two fully verified 72-second movies. Its raw `driver-completion.json` retains the state at driver completion, before owner inspection. The owner subsequently opened all final required images and full prints, recorded the visual choice separately, restored all six original-byte checkpoint packages and completed a true Git-index-only copy test with no preexisting raw NPZ. Both movies were fully decoded again in that isolated copy. Final results and limitations are in `docs/transport-v3-results.md` and `docs/owner-report.md`; the original reviewer alone may close P16-CR-001. No further render or driver is running or required for this edition.
