# Development record

Owner /root/p16. The work is a small printmaker's language for fictional arms. The critical uncertainty is whether two clips, local placement and reflection can coexist in portable SVG while still naming the precise line of a drawing instruction. The useful workflow is to revise a charge in one region of a shield, then regenerate a whole roll of arms.

## V0 · Clipping proof

Before building the compiler, test a translated, reflected asymmetric stamp under a vertical region clip and a triangular shield clip. Four raster samples must discriminate stamp, erased spill on both sides, and the transparent exterior. Inspect the line metadata on the stamp. Stop and change coordinate representation if any expectation fails.

The first control mistakenly sat inside the reflected triangle and sampled gold; moving that control above its bounding box gave the expected navy. Final Inkscape raster measurements and recovered source line are in evidence/probe.txt. Adopt one global coordinate space for every clip. The next risk is translating an author's nested region syntax to those coordinates without stretching the charge.

## Design decision

Four alternatives were compared: a manuscript with an illustrated letter per plate (strong image, imprecise selection); a family-tree canvas (explains nesting but hides the finished roll); a full-screen terminal (precise diagnostics, poor ink comparison); a letterpress proof table (paper stock holds the large proof, a lined source galley sits beside it, and a specimen register selects plates). Chose the last. Use deep pine ink and cream stock, restrained terracotta for selected controls, 16px body type and a distinct monospace source face. A narrow screen places the proof immediately before the source. No motion is required.

## V1 · Source to a portable roll

Implemented two recursive partitions and five ordinaries, six original charge cuts, local positions, three orientations, per-layer source coordinates and diagnostics. The same compiler serves the editable desk and command-line press. A generated roll embeds its source; a downloaded three-plate roll reopened in an empty editing session. Chromium exercised selection by keyboard and actual painted ink, recoloring, errors and correction, reload and both downloads at 1320 and 390 pixels. Node checks named nested partitions, CRLF source offsets, malformed ownership and output determinism. See examples/fieldbook.svg and evidence/desktop.png, narrow.png, atlas.png. Independent inspection is assigned to /root/p14. Remaining gap for deeper exploration: a charge crossing two field tinctures currently has one fixed ink.
