# Development record

Owner /root/p16. The work is a small printmaker's language for fictional arms. The critical uncertainty is whether two clips, local placement and reflection can coexist in portable SVG while still naming the precise line of a drawing instruction. The useful workflow is to revise a charge in one region of a shield, then regenerate a whole roll of arms.

## V0 · Clipping proof

Before building the compiler, test a translated, reflected asymmetric stamp under a vertical region clip and a triangular shield clip. Four raster samples must discriminate stamp, erased spill on both sides, and the transparent exterior. Inspect the line metadata on the stamp. Stop and change coordinate representation if any expectation fails.

The first control mistakenly sat inside the reflected triangle and sampled gold; moving that control above its bounding box gave the expected navy. Final Inkscape raster measurements and recovered source line are in evidence/probe.txt. Adopt one global coordinate space for every clip. The next risk is translating an author's nested region syntax to those coordinates without stretching the charge.

## Design decision

Four alternatives were compared: a manuscript with an illustrated letter per plate (strong image, imprecise selection); a family-tree canvas (explains nesting but hides the finished roll); a full-screen terminal (precise diagnostics, poor ink comparison); a letterpress proof table (paper stock holds the large proof, a lined source galley sits beside it, and a specimen register selects plates). Chose the last. Use deep pine ink and cream stock, restrained terracotta for selected controls, 16px body type and a distinct monospace source face. A narrow screen places the proof immediately before the source. No motion is required.

## V1 · Source to a portable roll

Implemented two recursive partitions and five ordinaries, six original charge cuts, local positions, three orientations, per-layer source coordinates and diagnostics. The same compiler serves the editable desk and command-line press. A generated roll embeds its source; a downloaded three-plate roll reopened in an empty editing session. Chromium exercised selection by keyboard and actual painted ink, recoloring, errors and correction, reload and both downloads at 1320 and 390 pixels. Node checks named nested partitions, CRLF source offsets, malformed ownership and output determinism. See examples/fieldbook.svg and evidence/desktop.png, narrow.png, atlas.png. Independent inspection is assigned to /root/p14. Remaining gap for deeper exploration: a charge crossing two field tinctures currently has one fixed ink.

## V2 · Readable wide captions

/root/p14 reproduced a 75.5px overlap between two legal Chinese titles; repeated W/M collided by 96.62px. Replaced the character-count switch with width-budgeted, multi-line captions and variable row heights. The two review cases, a 42-character CJK caption and a short Latin caption now render with all observed edges at 24–208 units inside a 232-unit cell; “Oak” keeps its natural glyph advance. Also switched the second plate's chevron to dark ink so the gold bird remains legible at their crossing. Real desktop/mobile measurements run inside browser_test.py. Next: a single source charge still cannot take the opposite field ink across a nested seam.

## V3 · Counterchanged stencils

Implemented counterchanged for ordinaries and charges. The compiler walks the background leaves in the containing plate or part, joins equally colored leaves into two reusable clips, and renders the same transformed silhouette with the opposite local tincture. A leaf with one ink or a field with three inks yields a positioned error. The original source span remains shared across the two visible inks. Browser and CLI consume the same semantics; the default third plate now crosses a horizontal seam and the separate counterproof spans four nested regions. Caption wrapping also preserves grapheme boundaries and short English names stay on one line.

Compared the dark-blue single-ink bird to the same counterchanged bird over a checkerboard. Four interior quadrants contributed 898, 1,145, 578 and 1,077 unambiguous printed samples. All 3,698 switched to the opposite ink; the fixed-ink edition visibly changed 1,723. raster_test.py obtains its stencil reference independently by printing a black bird on paper. Browser verification selects the identical source instruction from both painted halves of the key. Rebuilt and visually opened the main roll and side-by-side control. Both screen sizes passed the end-to-end source edit, diagnostics, persistence, export and reopen tests. The scope is the two base field inks at a given nesting level; later layers overpaint in source order, and the compiler makes no historic or registry judgment. Final independent measurements are recorded in reviews/p14.md.

The final independent boundary run also caught a collision between title and source imprint on a single 300-unit plate. Placed the imprint on its own line for one-column rolls. Real Chromium text-box measurements now separate those two rows by 2 units, and the 300px standalone Inkscape print was reopened visually. The shared browser regression runs at both viewport sizes.
