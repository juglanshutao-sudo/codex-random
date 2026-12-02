# V0 · point-source falsification

Test in exact arithmetic before authoring the renderer. Place the screen at depth 10 and the blocker at depth 5.

- A centered lamp at depth 0 must cast a square from ±1 to ±2.
- Move the lamp to (3, −2, 0). The shadow centroid must shift to (−3, 2) while preserving width 4.
- Place the same blocker at depth 2 under that lamp. The centroid must shift to (−12, 8) and width become 10.
- A blocker on, behind, or beyond the lamp/screen boundary must fail. A positive separation with magnification above 64 must also fail.

Any wrong sign, constant scale across depths, or unbounded projection falsifies the central mechanism. The next stage will test multi-object composition, temporal serialization, and the visual result.

Considered three delivery approaches. A video render could have high visual consistency but gives up a self-contained editable vector loop. A runtime SVG script could reproduce the equations on each frame but depends on script execution. The selected compiler writes declarative SVG animation and a static contact sheet from a strict JSON score, with the same validated projection model for both. The paper-cut art uses original shape coordinates.
