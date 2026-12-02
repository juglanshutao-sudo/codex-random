# 纸偶动作谱 — Design contract (V0 → V1)

Owner: `/root/p14`; project `20261202-d5305138-P14`; scope is this directory only. Ordinary design and implementation are authorized. Root owns all Git, shared indexes and independent review. This is an animation authoring tool, distinct from P04's DLS velocity-control research: its principal unit is a saved, editable pose score and its output is composed artwork.

## Actual workflow and evidence

Read on 2026-12-02, before implementation:

1. **Blender IK Constraint**, official manual: <https://docs.blender.org/manual/en/4.2/animation/constraints/tracking/ik_solver.html> and indexed official 5.0 documentation. Read target/pole, chain length, stretching, position weights and solver ordering. The 4.3 URL returned HTTP 402 through the web fetch service; official indexed text was readable. Observed workflow: artists specify end goals and control which links participate, rather than manually keying every joint. Design inference: expose independent target, limit, priority and residual fields. We do not claim Blender compatibility or full tree IK.
2. **Aristidou & Lasenby, FABRIK (2011)**, author-hosted full paper: <https://andreasaristidou.com/publications/papers/FABRIK.pdf>. Read Algorithm 1, §4.1 multiple end effectors, §4.2 joint constraints and the singularity discussion. Algorithm 1 separates out-of-length reach and preserves segment length; constraints belong inside iterations. We implement established CCD plus exact two-link seeding, not a novel solver or a reproduction of all FABRIK claims.
3. **Synfig Basic Bone Tutorial**: <https://wiki.synfig.org/Doc:Basic_Bone_Tutorial> and <https://wiki.synfig.org/Skeleton_Layer>. Read the fixed-joint arm workflow, layer grouping, crosshair placement, child bones and linking. Direct evidence: cutout animation needs aligned pivot centers and separately attached rigid pieces. Our renderer draws rigid pieces around solved pivots; no mesh deformation, image import, or Synfig file compatibility is promised.
4. **Blender Grease Pencil Armature Modifier**, official indexed documentation: <https://docs.blender.org/manual/en/5.3/grease_pencil/modifiers/deform/armature.html>. Read named vertex-group binding versus bone envelopes. Design inference: paper part ownership must be explicit so moving an arm cannot deform unrelated scenery.

These are documented workflows, not interviews, market-size evidence, or hands-on trials of the three applications. No source code, figures or branded assets are copied. Reference content remains under its respective publisher license; project code and original geometry are MIT. FABRIK article is publisher copyright. Blender manual is CC-BY-SA; Synfig documentation license is not established here, so no text/art is redistributed.

## Complete authoring loop

`init / inspect → edit keyframes / contacts / limits → validate → render a range → read residuals + contact sheet → reopen recipe → revise → export SVG frames, PNG, GIF, MP4`.

A human-readable JSON score owns rig proportions, named limb chains, task-space target tracks, root translation/rotation, contact intervals and world anchors, curve interpolation, palette, paper material and stage composition. No code edits are required to make a new gesture. CLI errors are actionable and do not overwrite the input unless explicitly requested. An export includes the exact source recipe, export settings, per-frame joint positions/targets/residuals and a manifest.

## Solver contract

Coordinates are world units, x right and y up, angles degrees. Every limb has a fixed anchor in the torso frame, positive link lengths, a rest pose and relative angle limits. Root position and torso rotation are authored tracks. Four named limbs are the default, but the data model accepts any positive number of chains and links.

CCD updates a joint angle, applies its bounds, then rebuilds positions by forward kinematics; lengths never change. Two-link chains use analytical inverse-kinematics candidates as deterministic seeds to avoid collinear CCD traps. Original targets remain recorded. Distance bounds are a proven geometric rejection; a constrained solve with residual is described as unresolved/constraint-limited, never falsely declared globally unreachable.

Contact intervals have explicit world anchors and half-open time semantics, except the final score endpoint. `pins-first` solves locked-chain angles and root translation together to minimize contact error before root preference. `root-first` keeps requested root motion and reports pin error. Bone lengths and joint limits always outrank endpoint matching. Contradictory contacts return `contact_conflict`; they do not stretch limbs. The root's requested and realized positions are both exported.

Sample frames sequentially from t=0 to support deterministic warm starts. Range exports preserve the full-score trajectory by solving the prefix first. Smooth curves act on authored values; no post-solve coordinate blending may violate lengths. Root/body, limbs, end-effector targets and attachment points remain distinguishable in pose data.

## V0 risk protocol (frozen before running)

Risk: translating an already solved skeleton and snapping a locked foot afterward silently changes bone lengths. Known-answer fixture: a 1+1 two-link leg with root (0,0), knee (0.6,-0.8), foot (0,-1.6); translate root by (0.8,0), then snap the foot. The naive method must fail the 1e-9 length tolerance. Production success: lengths within 1e-8, feasible pin error below 2e-4, angles within 1e-6 degrees; an impossible root request under pins-first must yield root correction and preserve the pin. Preserve failed baseline output. Maximum prototype effort: one solver design and targeted corrections, not a platform rewrite.

## Four visual directions

| Direction | Layout / material / motion | Decision |
|---|---|---|
| Measurement atelier | White drafting sheet, graphite grid, thin numbered skeleton | Excellent for diagnostics; too clinical for final animated artwork. Keep as optional rig overlay. |
| Shadow theatre | Black cutouts, amber projection, deep silhouettes and strong asymmetry | Readable motion but hides joint ownership and near/far limbs. Keep as palette preset. |
| Cut-paper proscenium | Cream stock, indigo/coral limbs, circular brass pins, arched backdrop and stage floor | **Selected.** Rigid parts and pivots make the mechanism visible, while stage composition serves finished shorts. |
| Mobile sculpture | Sparse suspended pieces, orthographic galleries, monochrome metal | Strong geometry but implies hanging forces that the kinematic model does not simulate. |

The final render is a composed stage with a small title/cue, central character, controlled shadow, layered backdrop and frame/progress annotation. Palette, character silhouette, limb width, head size, texture amount, camera bounds, backdrop style and props are editable. Diagnostic rendering may add goals, residual connectors, contact marks and selected joint labels; finished animation stays uncluttered. Output text defaults to English for portable font coverage; JSON and CLI accept Unicode labels. Rendered files are not browser screenshots.

## Acceptance and scope limits

Three authored original shorts: stationary greeting, planted-foot bow / offering, and an alternating-contact side step. Validate actual exported data independently: fixed bone length, bounds, contact slip, target residual honesty and frame-to-frame continuity. Check invalid JSON, missing tracks, edit/reopen/range semantics, intentionally unreachable goals, conflicting contacts, and arbitrary-link chains. Decode MP4 with FFmpeg and inspect decoded frames, GIF and contact sheets visually.

No GUI, physical balance, collision avoidance, skin deformation, sound, automatic locomotion or real-time guarantee. Contact constraints are kinematic; artistic pose quality still depends on the score. V2 is pending independent review. V3 candidate: authored cue/clip composition with transition contact validation and reusable partial-gesture tracks, if review confirms it closes a practical gap.
