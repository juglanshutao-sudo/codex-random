# Auditable adaptive force slices — implementation plan

> Native implementation by the original owner, as explicitly requested. No subagents or Git operations. The writing-plans and verification-before-completion skills guide decomposition and evidence; user authorization overrides additional approval gates.

**Goal:** Produce replayable inner/outer force slices with an exact bound for the saved generator model and a usable edit/analyze/export workflow.

**Architecture:** HiGHS proposes a scalar moment multiplier; exact rational face reconstruction certifies a support point and bound. Adaptive polygon refinement and an independent standard-library replayer operate on saved certificates. A separate product-edge oracle supplies evaluation truth for small fixtures.

**Tech stack:** existing Python/SciPy/NumPy/Matplotlib, standard-library Fraction and unittest; no new runtime dependencies.

**Spec:** v3/docs/design.md. Version target1.1.0. Preserve V1 artifacts. Only this project directory is writable.

## Review focus

- Report checksum alone must not conceal mathematically altered data: rehash tampered certificates in tests.
- Tiny outside moment must not be turned into a nonempty slice by a floating tolerance.
- Degenerate diagonal segment requires a distance target, not zero area success.
- Coordinate edits must change design binding and reject old certificates.
- Bad scaling may defeat the LP but must not manufacture a proof from its status.

## Task 1 — exact support and independent certificate contract

Files: create wrench_fixture/certified.py, wrench_fixture/replay.py; tests/test_adaptive.py.

Interfaces: adaptive_domain(design, moment=0, tolerance=0.05, budget=48) -> JSON-safe certificate; verify_domain(design, certificate) -> audit. Replayer imports no production LP/support/hull code.

- [ ] Write analytic diamond/rectangle, tiny-empty, tamper and budget tests; execute and retain actual missing-module red log.
- [ ] Implement canonical rational triangle model, exact scalar-dual support reconstruction, rational enclosure/hull/distance and report digest.
- [ ] Implement independent reconstruction and replay checks; execute first semantic tests.
- [ ] Save stable source group and communicate root checkpoint.

## Task 2 — usable edit/refine/replay/export

Files: modify model.py, cli.py, __init__.py, pyproject.toml; create adaptive_render.py; tests CLI workflow.

Interfaces: edit positions/normals explicitly in SI; refine <design> --case --tolerance --budget --out; replay <design> <certificate> --out. Export report is bound to resolved design.

- [ ] Test geometry edit roundtrip and old report rejection before changes.
- [ ] Implement CLI persistence, complete CSV/JSON and printable PNG/SVG.
- [ ] Run original26 tests and new CLI tests, exercise installed package copy, open actual diagrams.
- [ ] Save stable source group and notify root.

## Task 3 — independent benchmark and adversarial evidence

Files: v3/oracle.py, v3/study.py, v3/examples/, v3/evidence/, v3/demo/.

- [ ] Implement product-edge oracle without production imports and verify known diamond/rectangle/segment answers.
- [ ] Execute the frozen case/budget matrix; retain all results including losses/unknowns, wall time and actual query counts.
- [ ] Execute real edit geometry/mu/cap -> save/reopen -> refine -> replay -> print workflow and tamper counterexamples.
- [ ] Run complete tests and structural/file checks; open all new rendered artifacts.

## Task 4 — truthful handoff and stable manifests

Files: README.md, docs/owner-report.md, docs/iterations.md, project.json, v3/docs/references.md, v3/docs/results.md, v3/source-manifest.json, v3/artifact-manifest.json.

- [ ] Record exact source readings, proofs/limits, current evidence and remaining independent review status.
- [ ] Mark old manifests historical without using them as source inputs; new manifests exclude mutable metadata/reviews/logs and themselves.
- [ ] Generate final manifests after stable production source; check changes to mutable metadata do not alter source digest.
- [ ] Freeze V3 for root's actual independent review; no self approval.
