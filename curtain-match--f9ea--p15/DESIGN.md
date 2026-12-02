# 帘幅对花裁剪台 · workroom brief

20261201-f9ea0616-P15, category D, /root/p15, curtain-match--f9ea--p15.

A maker with an actual roll measures the usable length, phase at its leading edge, distance between stitch lines, vertical repeat, and the drop observed between opposite stitch lines. The maker chooses the motif position at the first finished header and specifies full-width drops, turnings and finished height. The tool labels cuts in roll order, then reconstructs the assembled face in hanging order. Its output is a practical single-roll cutting ticket, reusable job file and proportional schematic proof. The critical risks are sign/hem errors at the stitch line and a roll that appears long enough until placement waste is included.

## Workroom references and demand

- In a November 2023 sewing discussion, a maker preparing living-room drapes described joining two 160 cm widths per curtain and buying extra fabric for matching. Replies described checking a possible half drop and placing the motif at the finished heading before cutting. This is a concrete user-reported job; the maker did not specify a repeat or use this software. [Original sewing question and replies](https://www.reddit.com/r/sewing/comments/17yss1x)
- Sew Helpful demonstrates a 210 cm cut with a 55 cm half-drop repeat favoring an odd/even cutting order and the same cut with 50 cm repeat favoring alternation. Their workroom also treats split widths in a pair as a distinct case. Check both 210 cm cases, optimize the actual end position for fixed registration, and mark cut and hanging identities separately. We handle whole widths. [Half drop repeat pattern explained](https://www.sew-helpful.com/half-drop-pattern-repeat.php)
- Workroom Tech’s recorded yardage workshop teaches a maker to label groups, cut A then B and sew A/B in alternation. It describes an ordering margin separate from cutting. Our input is the already squared usable roll and the positions are a cut plan, not an ordering estimate. [Episode 41](https://www.workroomtech.com/post/30-minutes-with-workroom-tech-episode-41-calculating-yardage)
- Jane Clayton's making guide matches the fabric face-to-face, pins and allows for turnings. Split half widths at returns require special handling. Our seam check is at the finished fold after the heading, with a physical pin check still required. [Making curtains, steps 14–15](https://www.janeclayton.com/uk/advice/how-to-make-curtains/)
- The Studio 12 Designs worksheet hosted by BIID gives a real published work example: four 138 cm widths, 230 cm finished drop, 15 cm top and bottom and 72 cm repeat. We reuse those measurements in the first example. Roll stock, usable stitch spacing, starting mark and print proxy are illustrative. The worksheet's inconsistent sum on p. 8 is not used as a reference answer. [Window surveying and fabric calculation](https://biid.org.uk/sites/default/files/How%20to%20Survey%20Windows%20and%20Calculate%20Fabric.pdf#page=9)
- The Sanderson Curios design book specifies Wisteria Falls at 137 cm nominal width, 167 cm vertical half drop, and Manila at 142 cm nominal width, 43.5 cm vertical quarter drop. These are actual fabric specifications. Example stitch spacings, motif phase, usable roll and window job are hypothetical; no design artwork was copied. [Curios specification book](https://cdn.sandersondesigngroup.com/cms-upload/pfwhtgum/sanderson-curios_ddb.pdf)

These are public workroom methods, a training example and supplier specifications. No physical roll was cut and no interview or user adoption is claimed. All interface graphics, patterns, tests and code are original. External sources retain their own copyrights.

## Design decision before implementation

| Direction | Organisation, materials and first operation | Tradeoff |
|---|---|---|
| Stitch ledger | Cream cutting ticket, dark green text, ink illustrations, paired serif title and numeric table. Measurements at left, assembled cloth on the bench at right. | Selected. Shows a seam and allows measuring the roll in the same view. |
| Bolt scanner | Dark horizontal roll, whole-width color lanes, scrubber at blade. | Makes roll depletion obvious but finished adjacency hard to evaluate. |
| Pattern atlas | Full-screen swatches, narrow numbered gutter, floating settings. | Strong pattern comparison, obscures cut lengths and assembly. |
| Fold-out job envelope | Monochrome, serial print tickets and tabbed accordion controls. | Excellent portable printout but hides response to parameter changes. |

Use warm paper with a light, flat mint bench, indigo and copper schematic cloth, 14–16 px controls, a serif display title and sans-serif dimensions. Numbered hanging IDs and finished-fold measurements survive monochrome printing. Computed feedback follows edits immediately; a compact viewport puts the proof after the job selector and before the measurement editor. No motion is needed. Reviewed codex-designer's SKILL, design-methodology, craft-patterns and the tactile paper directory example.

## Acceptance

V0 enumerate the small critical case and disprove the naive hanging-order cut when appropriate; perturb the roll end by 1 mm. V1 implement validated measurements, exact single-roll fit, raw and finished phases, physical-scale SVG, saved/reopened job and printable cut list. V2 resolve independent use, implementation and visual findings. V3 pursue stronger practical workflow coverage indicated by the references and tests. No network, remote fonts or external packages required for the tool. Browser or Node 18+ for CLI; Python/Playwright, Chromium and Poppler used for verification only.
