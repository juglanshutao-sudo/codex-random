# V3 — reusable gestures and contact-aware composition

Design written before V3 implementation, 2026-12-02. Original V1 films stay byte-for-byte unchanged. V2 fixes are a distinct correction stage; V3 adds a new authoring mechanism.

## Reference and gap

Actually read official Blender NLA Sidebar text via authoritative indexed search: <https://docs.blender.org/manual/en/5.0/editors/nla/sidebar.html> (direct fetch unavailable). Relevant parts: distinct action/strip time, replace versus additive influence, fades, playback scale, and hold-forward extrapolation. These support a reusable, layered action workflow. We apply these ideas to task-space goals, not to blended solved joint positions. The earlier FABRIK paper's rigid-link/constraint principles still apply. No Blender source or text is copied; no Blender interchange claimed.

V1 edits an isolated score. V3 must reuse and combine excerpts, retime independently, transfer compatible limb gestures to another rig, and make contact ownership explicit. Merely adding templates or keyframe commands would not close this gap.

## Artifacts and commands

- `pinjoint clip score.json --start --end --tracks ... --out gesture.clip.json`: extract selected limb goals and optional root/rotation tracks to a self-contained editable clip. Target coordinates are expressed relative to each chain's torso-space anchor, divided by total chain length. Root displacements use torso height as a unit; rotation is a delta from excerpt start. Extraction records sample rate/source hash and includes exact authored key/contact boundary times as well as sampling points.
- `clip-key`: edit a clip's local time/normalized goal key. This changes a reusable gesture independently of any receiving score.
- `compose-init score.json --duration --pose-time --out plan.json`: freeze a starting pose/material/rig into an embedded base score for a new performance.
- `layer plan.json --clip --name --at --duration --weight --fade-in --fade-out --mode replace|additive --contacts ignore|import --hold --map source=target --out`: add/replace an embedded clip layer. Existing layers can be edited without rereading their source clips. No external paths are needed to reopen a plan.
- `compose plan.json --out composed.json --report report.json`: resolve layer influences, time maps and contact schedules; bake ordinary readable goal tracks on a declared grid; run the normal rigid solver; write quantified diagnostics.
- `plan-reopen composed.json --out plan.json`: restore the embedded editable plan. Ordinary export/replay still works, including range/full identity.

## Semantic contract

1. **Blend tasks, then solve.** Never blend solved joint positions. Preflight probe: midpoint of two unit links at 0° and 90° has length sqrt(.5), demonstrating why point blending violates rigidity.
2. **Normalized transfer.** For a source goal p, source root r, body angle θ, chain anchor a and chain length L, store `u = (R(-θ)(p-r)-a)/L`. At destination root r', angle θ', anchor a', length L', the candidate is `r' + R(θ')(a' + L' u)`. Compatible means explicitly mapped named chains with the same link count; destination limits remain authoritative. No claim of arbitrary anatomical retargeting.
3. **Layer evaluation.** Ordered layers. Replace uses `(1-w)*current+w*candidate`; additive adds `w*(candidate-first_candidate)` in normalized task coordinates. Effective weight = authored weight × smooth fade-in × smooth fade-out. Weight is finite in [0,1]. Each layer maps its duration linearly onto clip local time; clip curves remain editable. `hold` freezes the clip's final values after its interval, with no fade-out; this preserves a locomotion root offset. Without hold the layer has no influence after its interval. Zero-weight layers have no target/root/contact effect.
4. **Root and rotation.** They are selected explicit clip tracks. A root clip contributes normalized displacement from the base root evaluated at layer start, with optional world offset. Rotation contributes a delta relative to that base orientation. Resolve these first. Base target goals are then carried with the composed root/body before target layers are applied. Actual contact correction is deferred to the existing pins-first/root-first solver and remains reported.
5. **Contacts are discrete ownership, not weighted positions.** Importing a clip gives it contact ownership over its selected chains during its active window (and final state when hold is set), including its release intervals. At each source contact activation, map its pin to destination space using the composed requested root/body at that activation; that world anchor then stays fixed. Target blends/fades do not soften the pin. A zero-weight clip is inactive; any positive weight imports the declared hard contact schedule.
6. **Overlapping owners.** Base contacts are replaced only on chains owned by a contact-importing layer. Two importing layers on the same chain conflict if their states/anchors differ. Plan policy is `reject` (default), `earlier` or `later`. Reject stops before writing a score. Other policies select a declared owner and report rejected alternatives plus anchor separation; targets are never silently moved to hide that choice. Contact schedule boundaries are included in the baked track grid.
7. **Baking and replay.** Compiled ordinary scores retain the full embedded plan and a nonrecursive plan hash. Target/root/rotation keys are baked at FPS plus exact event times, using linear interpolation between samples. This is a declared approximation, not an exact continuous retiming claim. The plan has no generated report/media/review hashes; exported manifest does not hash itself or mutable bookkeeping.

## Measurable acceptance

- Known normalized two-link transfer agrees with a hand-computed scale/translation answer.
- A single full-weight same-rig layer reproduces source task-space goals at extraction sample times; blending respects the hand-computed weighted goal.
- Layer root/weight/fade/hold and mapping behavior have deterministic checks.
- Hard contact ownership survives target blending; reject/earlier/later conflict choices are demonstrated, with anchor distances and actual solved residuals.
- One new 9-second multi-action performance combines compressed stepping, an independently retimed wave, and a later offering/bow, using altered compatible arm proportions. Export full and selected range; re-open plan, compile again and repeat export.
- At least one deliberately conflicting or overreaching composition remains explicit, with residuals, root correction, bone/angle/contact/continuity diagnostics. Do not label every valid file physically successful.
- New MP4/GIF/SVG output is actually decoded and representative images opened. Original V1 file hashes stay unchanged.

## Limits

No motion-capture retargeting, dynamics, optimal contact scheduling, collision avoidance or automatic narrative generation. Hard contact boundaries can produce discontinuities if authored inconsistently; report them. Global constrained IK infeasibility is not proved by a solver residual. Artifact is a CLI composition system, not a new GUI.
