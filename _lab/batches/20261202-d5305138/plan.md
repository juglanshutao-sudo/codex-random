# 20261202-d5305138 Implementation Plan

Goal: deliver 16 distinct projects under the repository v3 specification, including at least four verified research projects and four demand evidenced projects.
Architecture: isolated batch branch, non-overlapping project directories, root-only serialized Git/API writes. Sixteen distinct owners; reviewers never implement the content they approve. At most three child agents live beside root. Native lightweight orchestration with Superpowers planning/testing/debugging/review methods, adapted to user-authorized parallel independent projects and no ordinary approval pauses.
Spec: ../../../Codex_自主研发实验室_项目说明书_v3.md, remote blob b0985ad650e3dceb96f5523b872de2f1d4c533e8; main start a911e9d637591a76be1cbd935f192a878d4282a7.

## Global constraints

- 16 project owners, P01–P16; no helper or catalogue counted as project.
- Research projects: at least three different independent reviewers each; other projects at least one.
- V0 real core verification, V1 complete implementation, V2 review fixes and recheck, V3 substantial deepening; no fabricated iterations.
- Shared registration must precede main development. `lab/coordination` updates are conditional, append-only by batch ownership; reread and rededuplicate after conflict.
- Only batch directories and necessary derived catalogue touched. No force push or deployment.
- Every practical tool has evidence of workflow demand; every project reads at least three substantial primary references and records gaps.
- GUI only if actually runnable/verifiable; CLI and rendered deliverables selected for their workflow. Rendering is never called a browser screenshot.

## Work sequence

- [x] Read specification sections 0–15, appendix A/C as relevant; inspect repository and initial clean status.
- [x] Parallel discovery: historical/coordination mechanisms, runtime/design requirements, research references.
- [x] Freeze 16 selected + at least 6 genuinely distinct reserve candidates across at least 3 categories.
- [x] Register claims by short conditional transactions, verify visible remote records.
- [ ] Dispatch P01–P16 owners in waves; each writes design, meaningful tests, core V0, full V1, evidence and metadata.
- [ ] Root commits immutable review targets; dispatch independent reviewers, return defects to authors, independent retest.
- [ ] V3 closes important benchmark/experience gaps with actual implementation and new-risk verification.
- [ ] Independent final release audit, quotas/roles/file manifests validation.
- [ ] Publish to batch branch, integrate on latest main, regenerate existing catalogue without replacing manual README.
- [ ] Verify remote commits and critical files; report exact counts, results and remaining limits.

## Review focus

Scientific comparison fairness and dtype/units; failed cases retained; output and persistence re-opened; invalid input atomicity; bounded searches report uncertainty; no false platform/deployment claims; source bytes tied to reviewed version.

## Rulings

User explicitly authorized autonomous choices, source pushes and normal shared integration; skill confirmation steps for those do not apply. User v3 overrides designer two-round cap and old one-project limits. No browser currently verified; no GUI completion claims will be made without new successful evidence. Git CLI public read works but authenticated push does not; GitHub connector conditional Git ref API is the equivalent write mechanism.
