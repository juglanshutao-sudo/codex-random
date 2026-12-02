# P14 owner report — V2 corrections and substantive V3

Date: 2026-12-02. Package version: **1.1.0**. Status: **implemented_pending_review**. Original V1 owner report, three films, original reviewer reports and reviewer evidence are retained. The root agent controls Git and review targets; this owner has not committed or self-approved changes.

## Delivered outcome

P14 now supports a complete reusable-gesture workflow: extract selected limb/root/rotation channels from a score, edit a normalized clip, embed it in a saved performance, map it to compatible destination chains, retime and blend ordered layers, resolve explicit contact ownership, compile to a normal readable score, reopen the embedded editable plan and render/replay full or selected ranges.

This closes a concrete gap in V1: an authored isolated action can now become a reusable component of a different performance. The feature is implemented in `pinjoint/composition.py` and `pinjoint/composition_cli.py`, with seven CLI commands, persisted clip/plan schemas and measured composition reports. It is not an additional preset or a rename of the old keyframe editor.

The V2 review corrections reject invalid audit numeric data and protect foreign/mixed output directories. Same-input red → green details are in [v2-corrections.md](v2-corrections.md). P14-CR-001 and P14-CR-002 await independent closure; the author evidence is not an independent review.

## Reference, design and rejected baseline

V1 primary reading remains documented in [design.md](design.md): Blender official IK and Grease Pencil documentation, the authors' FABRIK paper, and official Synfig rigid-cutout/bone workflows. For V3, the official [Blender NLA Sidebar manual](https://docs.blender.org/manual/en/5.0/editors/nla/sidebar.html) was actually read through authoritative indexed text, covering action/strip timing, replacement/additive influence, fades and hold-forward. Direct page fetch was unavailable; no interactive Blender NLA testing or interchange is claimed.

[V3 design](v3/design.md) was written before implementation. The new failure probe, `tools/v3_blend_probe.py`, demonstrates why interpolating solved endpoints is unsuitable: the midpoint of unit links pointing at 0° and 90° has length **0.7071067812**, an error of **0.2928932188**. Its actual failed assertion is retained in `evidence/v3/blend-probe-red.txt`. The production pipeline blends end-goal tasks and then solves rigid IK.

## Creative workflow and artifacts

**A visitor at the paper bridge** is a new 9-second, four-layer performance. A 6-second two-step action is retimed to 4 seconds and holds its final root/contact state; an independently retimed greeting overlays the moving character; an offering and additive root lowering form a later bow. The receiving character has 1.20-unit arms versus the source's 1.05, with changed shoulder anchors. All layers retain their editable source content inside the plan.

| Artifact | Location |
|---|---|
| Edited, reusable action clips | `examples/v3/{walk,wave,wave-edited,offering,lowering}.clip.json` |
| Receiving rig and stage | `examples/v3/visitor-rig.json` |
| Editable four-layer plan | `examples/v3/performance.plan.json` |
| Compiled normal score | `examples/v3/performance.json` |
| Reopened plan and second compilation | `examples/v3/reopened.plan.json`, `recompiled.json` |
| Main MP4 / GIF / SVG frames / contact sheet | `outputs/v3/performance/` |
| Nonaligned interval and exact replay | `outputs/v3/range/`, `outputs/v3/replayed-range/` |
| Contact conflict and selected-later score | `examples/v3/conflict.plan.json`, `conflict.json` |
| Deliberate overreach and diagnostic media | `examples/v3/overreach.plan.json`, `outputs/v3/overreach/` |
| Full command log, reports, video probes, equality checks | `evidence/v3/` |

## Exact reproduction

Run from this project directory with Python dependencies installed from `requirements.txt` and FFmpeg/ffprobe available:

```bash
python3 -m unittest discover -s tests -p 'test_*.py' -v
python3 tools/build_v3.py
python3 -m pinjoint audit outputs/v3/performance
```

The build performs the actual CLI operations and retains argv, stdout/stderr and exit values in `evidence/v3/workflow-commands.json`. It generates only V3 examples/outputs and compares the original V1 files to their frozen hashes. Repeating it is supported for its complete, unchanged generated export directories; external additions are intentionally protected by refusal.

Useful standalone invocations against the delivered plan:

```bash
python3 -m pinjoint compose examples/v3/performance.plan.json --out my-performance.json --report my-report.json
python3 -m pinjoint render my-performance.json --out my-export
python3 -m pinjoint render my-performance.json --start 2.13 --end 5.37 --formats svg,sheet --out my-range
python3 -m pinjoint replay my-range --out my-replayed-range
python3 -m pinjoint plan-reopen my-export/recipe.json --out my-reopened.plan.json
```

The conflict is rejected before output files are written:

```bash
python3 -m pinjoint compose examples/v3/conflict.plan.json --out rejected.json --report rejected-report.json
# Expected exit 2: overlapping owners request different left-foot anchors.
python3 -m pinjoint compose examples/v3/conflict.plan.json --contact-policy later --out selected.json --report selected-report.json
# A valid score is saved, with diagnostics_passed=false and explicit consequences.
```

`compose` success means a valid compilation/report was produced; inspect `diagnostics_passed` to decide whether the movement meets the measured criteria. `audit` certifies data/geometry/declared residual consistency and sampled continuity; it does not equate an honest unreachable target with invalid serialization.

## Measured evidence

The full suite has **23 passing tests**. V3 known-answer checks cover normalized transfer to a longer/offset arm, weighted target mixing, retiming/root hold, zero weight, same-rig task reproduction at sampled times, fades, explicit conflicting contact ownership and compiled full/range consistency. The suite also includes the V1 rigid IK/contact/continuity tests and V2 invalid-number/output-directory protection tests. Tests are in `tests/`; final raw output is `evidence/v3/tests-final.txt`.

All numbers below come from the serialized pose audits and composition reports in `evidence/v3/results.json`:

| Measure | Main performance | Explicit later-owner conflict | Deliberate overreach |
|---|---:|---:|---:|
| Full score frame count | 216 | 216 | 216 |
| Max bone-length error | 3.33e-16 | 4.44e-16 | 3.33e-16 |
| Max angle-limit error, degrees | 0 | 5.68e-14 | 3.91e-14 |
| Max contact error | 7.11e-16 | 3.86e-14 | 7.11e-16 |
| Max effective endpoint residual | 7.11e-16 | 0.165007 | 1.386016 |
| Max authored-target residual | 0.565234 | 2.161592 | 1.386016 |
| Max root correction | 0 | 0.968880 | 0 |
| Max consecutive-frame joint step | 0.107262 | 1.984931 | 0.263760 |
| Unresolved chain samples | 0 | 125 | 42 |
| Sampled continuity threshold | 0.18 | 0.18 | 0.18 |
| `diagnostics_passed` | true | false | false |

The main performance's nonzero authored-target residual is an intentional visible tradeoff: hard foot anchors override the simultaneously blended foot goals. The effective pinned targets are reached to floating-point precision; no silent shortening or goal projection is used.

The conflict has overlapping left-foot anchors separated by **1.98 units**. Default `reject` fails with exit 2 and leaves both proposed output files absent. Explicit `later` selects the documented owner and preserves the rejected alternatives in the report. Hard foot locks are feasible after a root correction, but other goals and continuity fail. `contact_conflicts` describes authored ownership conflicts; `contact_conflict_frames` counts unresolved simultaneous physical pin constraints. These are different quantities, so the selected-owner example legitimately has recorded ownership conflicts and zero unresolved pin-conflict frames.

The overreach example retains the impossible target and its **1.3860** residual. It also fails sampled continuity near the authored change. No successful-motion claim is made for either negative example.

## Save, reopen and range boundaries

Actual replay results, not planned checks:

- Reopen the embedded plan, compile again: complete score bytes identical.
- Export `[2.13, 5.37)` on the global 24 fps grid: 77 frames, exactly equal to the matching full-score poses.
- Reopen that export and replay saved settings: pose JSON and representative SVG bytes identical.
- Default conflict rejection: no partial score or report written.
- Every generated V3 export passes full manifest/content verification and declares tool version 1.1.0.
- Every original file under V1 `outputs/wave`, `outputs/bow` and `outputs/step` is present with the original SHA-256. The old media were not rebuilt.

Exact final inventory/counts and test/audit exit codes are in `evidence/v3/final-verification.json`.

## Actual media and visual review

The main MP4 was fully decoded by FFmpeg and read by FFprobe: **H.264, 1000×720, 24 fps, 216 frames, 9.000 seconds**. Pillow iterated every GIF frame: **216 frames, 9000 ms, 800×576**. The diagnostic overreach MP4 was fully decoded: **48 frames, 2.000 seconds**, exported from score time 1 to 3. Exact decode commands and probe results are retained in `evidence/v3/results.json`.

Opened the new contact sheet and actual decoded video frames using `view_image`. The four-stage movement is visible; the cutout joints and feet remain inside the composition; the serif title, short subtitle, bottom cue and progress line remain legible at the delivered frame size. The overreach diagnostic visibly separates the red target from the extended hand and labels the 1.3860 residual. The sheet exposes the crossing-leg stage during the step; it is authored two-dimensional cutout overlap, without collision simulation. No browser screenshot or interactive UI test is claimed.

## Semantics, tradeoffs and remaining limits

Task-space normalization uses each chain's total length and torso-relative anchor. Transfer requires explicit one-to-one mapping with matching link counts. Destination lengths and joint limits remain authoritative; matching topology does not guarantee feasibility. Root displacements use torso height and layer-start body orientation. Ordered replace/additive composition is deterministic; changing layer order can change goals and contact ownership.

Contacts are discrete hard ownership. Any positive authored layer weight imports the whole declared schedule, including releases; target fades do not soften a pin. Zero weight removes all that layer's influence. Default conflicts reject; explicit earlier/later policies do not promise continuous motion. These choices are documented rather than inferred from arbitrary weights.

Extraction and compilation sample targets on declared grids plus event times. Between baked keys, interpolation is linear, so arbitrary continuous-time retiming is approximate. A sampled step threshold is a practical diagnostic at the chosen FPS, not a proof of continuous smoothness. General constrained CCD may have local failures; a nonzero residual is not an infeasibility proof.

The application remains a planar rigid-cutout CLI tool. It does not simulate balance, gravity, collision or cloth; does not import Blender/Synfig actions; and does not implement motion capture retargeting, automatic contact optimization or a drag editor. Very long/high-resolution projects are unbenchmarked. Compilation writes a score and report sequentially; no cross-file transactional guarantee is claimed. Export replacement is designed for normal local single-writer use, not hostile filesystem races.

No further optional testing is needed for this handoff. Independent review should now reproduce the two V2 findings on the fixed target, inspect V3 task/ownership semantics and media, and decide closure. A later product improvement could add user-selected contact transition blends with explicit continuity budgets, but that is outside this implemented version.
