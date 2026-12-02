# Hinge Lantern · 铰链灯笼

An interactive paper lantern for people who enjoy spatial art. Pull the opening control to watch six engraved panels unfold. Joining a cut edge and releasing a different hinge changes which panels travel together. The same solid can produce hundreds of opening paths. Pigment, fan lines and the letters A–F follow the material throughout.

![A cubical lantern unfolding on the stage](evidence/v3/desktop.png)

## Visit the studio

From this directory, serve the static files with Python 3.

```sh
python -m http.server 8014 --bind 127.0.0.1
```

Open <http://127.0.0.1:8014/> in a modern browser. The page uses native JavaScript modules and SVG. All artwork is generated locally. The studio has no package install, account, network data or rendering service dependency.

1. Choose **Cubical** or **Oblique**. Drag **Opening** from closed to flat. Drag on the stage to orbit, or use the rotation buttons. **Plan view** looks directly at the fixed top panel.
2. The stage marks the proposed join (+) and release (−) through the panels. Tap one of the dashed cut edges or choose **Edge to join**. Select **Hinge to release** from the loop that would be formed. **Exchange hinges** transfers the connection, preserving one connected tree. The formerly released hinge is selected for joining, so pressing exchange again reverses that edit.
3. Read **At 100%** below the exchange button. It reports positive-area intersections at the fully open endpoint, even while looking at a different opening. When panels overlap, **Find a clear exchange** previews a six-panel net reachable with one change. **Next clear exchange** cycles through alternatives in ascending root-aligned bounding-box area. Use **Exchange hinges** to apply the preview; pressing it again reverses the edit. [Example preview](evidence/v3/desktop-clear-preview.png)
4. Press **Capture pose** to append the current form, hinge tree, camera and opening to the score. Numbered poses recall a frame, **Undo pose** removes the last frame, and **Replay** traverses them in order. **Pause** holds the current view. Replay starts from the first stored frame. Up to 16 poses fit in one score.
5. Use **Save score** to download a JSON file with the currently displayed pose and the entire score. **Open score** restores both. Changing the solid or closing the page can discard unsaved edits. For a four-pose demo, open [amber-to-oblique.json](examples/amber-to-oblique.json) and replay it. Its final oblique net has three overlapping pairs.

Tab reaches both seam selectors and all commands. Native range keys step the opening and Home/End reach its endpoints. With reduced motion, replay jumps to the last pose and numbered buttons allow manual stepping. [Mobile capture](evidence/v3/mobile.png) · [Post-exchange plan view](evidence/v3/exchanged.png)

## Geometry and rendering

Each model is a closed convex quadrilateral mesh with six faces, twelve shared edges and eight vertices. The oblique model is a tapered, strongly sheared trapezoidal frustum. Both meshes and the sample choreography were constructed for this project.

Five hinges in the dual face graph form a spanning tree rooted at A. The signed angle around each directed hinge uses the parent and child outward normals. At opening fraction *t*, the child rotates through *t* times this signed angle in its parent's frame. Composing those rotations from the root to a face moves the downstream subtree while preserving hinge endpoints. Neighbor panels may touch along their boundary. A convex polygon clip in the root plane flags only pairwise area above 1e−8 square model units.

A custom orthographic projection turns panel vertices into an SVG stage. The fan and silk pattern are bilinearly mapped on each face. The camera automatically fits the projected mesh to the viewport. During replay, consecutive poses sharing a tree interpolate opening and camera. A changed tree or solid uses a closed pose between the two configurations. Changing solids at closure is a cut between two different meshes.

## Comparators and provenance

The following public README files and their MIT repository license metadata were inspected on 2026-12-01. All executable code, mesh coordinates, motifs, icons and score data here are original. No external model, texture or library is bundled.

| Source and README revision date | Evidence in the source | Approach here and important gap |
|---|---|---|
| [FOLD](https://github.com/edemaine/fold/blob/824f9fa6f944248787b0b2077ef622761489201e/README.md), 2023-10-23 | Represents vertices, edges, faces, optional geometry and stacking information. | Explicit face adjacency supports tree exchange. The small score format understands two included meshes and has no FOLD import/export or general stacking order. |
| [Origami Simulator](https://github.com/amandaghassaei/OrigamiSimulator/blob/4a8184b745961473404a39fbe1d93ecf0280e3a8/README.md), 2025-03-03 | Iteratively solves small geometric displacements from crease forces, folding creases simultaneously. | A single opening parameter drives exact rigid rotations on a tree. It does not model sheet elasticity or general crease-pattern equilibrium. |
| [three.js](https://github.com/mrdoob/three.js/blob/355ff99e62a95c37da97e6511b70e616a63881e2/README.md), 2025-11-01 | Describes WebGL/WebGPU renderers and SVG/CSS3D addons. | A small SVG renderer keeps six patterned faces selectable. Mean-depth painter order can conceal facets inaccurately when their depths interleave. |

## Evidence and reproduction

Run the complete verification from this directory. The geometry and score checks require Node. Browser checks additionally use Python Playwright, a system Chromium or Playwright Chromium, and a local loopback socket. Tested with Node 24.22.3, Python 3.12.14, Playwright 1.62.0 and Chromium 156.0.8078.79.

```sh
python verify.py
```

To run individual checks or regenerate screenshots:

```sh
node tests/probe.mjs
node tests/score.mjs
node tests/clear-exchanges.mjs
python verify.py --capture /tmp/lantern-screenshots
```

| Stage | Goal, change and observed result | Remaining question |
|---|---|---|
| V0 | [Falsification plan and four design directions](evidence/V0-plan.md). Checked all 384 distinct labeled trees per solid at eleven frames each. Initial oblique shape produced no overlapping net. Replaced it with the documented tapered oblique frustum, then repeated the full sweep. Maximum endpoint drift 1.62e−15, length error 3.11e−15 and flat residual 2.22e−15. Zero cube trees and 68 oblique trees overlap at full opening. [Raw geometry output](evidence/v0.json) | An endpoint test cannot certify the intermediate sweep against collisions. |
| V1 | Added the patterned stage, orbit, tree exchange, score editor, validated import/export and reduced-motion stepping. Emulated desktop mouse and mobile touch both selected an exposed edge, dragged the opening, exchanged hinges, saved/reloaded four poses and reached the example's overlapping final net. Checked the rendered captures and replaced an unavailable export glyph with a drawn icon. [Raw browser output](evidence/browser-v1.json) | Browser emulation covers input and layout. Comprehension by a first-time visitor requires independent observation. |
| V2 | Reproduced the independent reviewer’s uncaptured-edit loss, then made active-form selection idempotent. Added through-panel join/release markers, clarified the endpoint label, and moved seam and capture controls together on phones. On a 390 × 844 viewport, Exchange moved from y=947.3 to 673.6, and Capture moved from y=1139.2 to 673.6. The desktop and mobile regression saved the edited tree after reselecting the active form. [Reproduced failure](evidence/v2/reselect-before.txt) · [V2 browser output](evidence/v2/browser.json) | The x-ray labels identify the prospective edits. A cut can have two separated copies; the marked copy is the nearer one. |
| V3 | Added clear flat-net previews reached by a single legal hinge exchange. A separate all-tree comparison found all 770 such transitions out of the 68 overlapping oblique trees, with 3–18 choices per tree. Saving while previewing retained the original tree. Desktop and phone tests applied the selected option and reversed it. [Exhaustive counts](evidence/v3/clear-exchanges.json) · [Final verification](evidence/v3/verification.txt) · [Phone preview](evidence/v3/mobile-clear-preview.png) | Preview ranks planar bounding rectangles in the fixed root coordinates. Rotating a sheet before cutting could change the material required. |

The reported overlap is geometric and two-dimensional, not a physical thickness, fabrication or collision simulation. Explicit score files provide persistence. The stage has no live-region description of individual facet orientations, and hidden seams remain accessible through the selectors.
