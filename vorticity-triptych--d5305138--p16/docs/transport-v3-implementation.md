# V3 transport and replay interface

The complete frozen 1728-frame run and final owner inspection are recorded in [V3 results](transport-v3-results.md). Both 72-second movies have been fully decoded; independent recheck is pending. This file describes the implemented comparison. The protocol and study JSON were hashed before implementing the transport module or running the main experiment.

## Commands

```bash
python3 -m unittest discover -s tests -v
python3 -m tidal transport-probe --output evidence/v3/analytic-translation-new
python3 -m tidal compare-transport --study recipes/transport-study-v3.json --recipe recipes/tidal-seam.json --output outputs/v3-new --segment-budget 1
python3 -m tidal verify-comparison --output outputs/v3-new
python3 -m tidal resume-pair --checkpoint outputs/v3-new/checkpoints/pair-0576.npz --frames 24 --output outputs/scratch/replayed-pair-0600.npz
```

Repeat the identical compare command until all six 288-frame segments close. Each partial command reports `render_pending`, the true completed frame count and 1728 as target. The renderer binds the source implementation files, study, score and encoding. A changed source or score cannot silently reuse a prior completed segment. Each completion record is written after both encoders close, actual ffprobe counts 288 frames each, and the exact pair checkpoint is saved. A successful final report contains two complete 72-second MP4s, three treatment prints, matched print states, per-frame mass ledger, six pair states and decoded contact sheets.

## Editable parameters without weakening the control

Copy the study JSON to a new file, edit `nx`, `ny`, `dye_scale` or `transport_cfl`, and select a fresh output directory. Both scalar methods receive the same edited resolution/clock. The current comparison requires float64 and RT0 for both; it does not allow a change that covertly gives one side more resolution or different forcing. The 72-second duration remains fixed.

To edit the event choreography, copy the scene recipe, alter emitters/forces/apertures and update `score_sha256` in the copied study using `tidal.score.score_hash` on that JSON. The mismatch error is intentional: it prevents an edited source from being silently labelled the frozen original experiment. Rendering regular scenes still uses the same editable recipe interface. A conservative `Fluid(Config(..., dye_dtype='float64', scalar_velocity='rt0', dye_scheme='fct-mc-ssp2'), score)` can be advanced, saved and reopened through the core API. Its ordinary `step()` uses the same source precision and operator order as the paired study.

## Complete state and timing distinction

The pair checkpoint contains one shared u/v/p state, both full dye arrays, exact score/study, frame/gap, all cumulative mass-ledger values, scalar work counters, observed timings, and the chained projected-velocity identity. Every array dtype/shape/byte and every metadata field is covered by an envelope SHA-256. Loading reconstructs and validates each scalar's full physical state through the strict checkpoint invariants. Changing the ledger or geometry without updating the checksum is rejected. It also checks the gap against end-of-step schedule semantics.

`physical_sha256` binds the two evolved physical states; `complete_envelope_sha256` additionally binds observation history such as measured wall-clock transport durations. A freshly repeated continuation has identical array bytes and deterministic ledger arithmetic, but measured runtime need not be identical. These two concepts are deliberately reported separately. A saved file loaded without advancing retains its exact full-envelope identity. A pair resume never reseeds or discards its mass expectation.

## Numerical scope

The conservative scalar update uses shared interior face fluxes, zero closed-face flux, multidimensional antidiffusive allowances and SSP RK2. Its dynamic substeps bound the sum of outgoing Courant numbers by the declared CFL. The flow solver and its timestep selection remain shared and unchanged. Source deposition, decay and [0,4] saturation occur after each common flow substep; a source is never reapplied for extra scalar subcycles. Any saturation or closing-mask loss is a recorded sink. There is no global scalar rescaling and no scalar-transport clipping.

RT0 preserves divergence on the fine subdivision, but its tangential velocity is piecewise constant across coarse cells. The MacCormack control uses that same field; the original V1 edition used bilinear tangential interpolation and float32 scalars. Consequently the V3 control is an algorithm comparison with controlled interpolation/precision, not a claim that its dye arrays equal the original V1 image. u/v/p are independently compared to the original V1 arrays at each saved boundary in the full-resolution frozen run.

## Observed pre-production diagnostic

The analytic translation data and actual chart are in `evidence/v3/analytic-translation/`. At 96×48 and 192×96, FCT's measured relative mass defect was zero at recorded float64 precision; MacCormack added 5.0663% and 0.7381%. Relative L1 errors were FCT 0.24865→0.07679 and MacCormack 0.33639→0.10959. Both broadened the known packet and flattened its peak. FCT had a slightly lower peak than MacCormack at both tested resolutions; it was not uniformly sharper. Measured scalar costs were approximately 0.086/0.078 seconds and 0.536/0.518 seconds for FCT/MacCormack in this small diagnostic. These timings do not predict full-resolution turbulent/obstacle cost.

The owner actually opened the diagnostic chart and observed peak flattening and phase/shape error on both schemes. It is a known-solution test with prescribed translation only for that test; the actual art trajectory continues to maintain and evolve its MAC velocity and pressure.

## Delivered checkpoints after cloning

Run `python3 tools/checkpoint_parts.py restore` before opening the six delivered V3 pair checkpoints. Their exact original NPZ bytes are tracked as lossless parts and manifests; raw NPZ are reconstructable local caches. Then run `python3 -m tidal verify-comparison --output outputs/v3`. [Checkpoint transport](checkpoint-transport.md) records root authorship and the actual size-limit reason. The owner rebuilt an actual Git-index-only temporary copy with zero initial raw NPZ, restored all six, strictly loaded all states and fully decoded both movies; see `evidence/v3/tracked-only-verification.json`.

The original producer report and driver completion retain their pre-inspection `pending` fields as raw chronology. Current authorial selection and inspection are recorded separately in `evidence/v3/owner-inspection.json`; independent review remains pending. The nine producer sources still match the render fingerprint. Duplicate segment movies have been pruned after full verification; use a fresh directory for a full rebuild.
