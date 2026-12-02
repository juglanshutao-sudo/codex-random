# Print brief

A print artist can change the five strip phases, choose which part of the infinite field fills a sheet, pull separate detail and block passes, then recover a specific rhomb using a ledger. The specific use case is preparing a small, repeatable edition at physical scale. The project assumes that a local CLI and an editable vector master suit this workflow. No studio interview or physical press trial was conducted.

## Reference decisions

| Work inspected | What it contributed | What this edition measures or changes |
|---|---|---|
| Simon Tatham, section on regular and singular pentagrids | Three-stage grid → mesh centers → rhombs illustrations explain why triple points make larger polygons. The neighboring limits give different completions. | Record an explicit global perturbation of the whole input grid; never choose arbitrary per-tile tie breaks. [Beyond “Beyond the wall”](https://www.chiark.greenend.org.uk/~sgtatham/quasiblog/aperiodic-followup/) |
| Bielefeld Tilings Encyclopedia, Penrose Rhomb | Substitution and matching-rule views identify the two rhombs; the golden-mean inflation scale characterizes the infinite construction. | Use area, edge lengths and adjacency for this finite rectangle. Counts include edge fragments and need not satisfy an exact asymptotic ratio. [Penrose Rhomb](https://tilings.math.uni-bielefeld.de/substitution/penrose-rhomb/) |
| M. Mazáč, Acta Crystallographica A, 2023 | The paper contrasts counting patches in finite approximants with its exact frequency calculation and explicitly discusses boundary fragments. | Ledger records real clipped mm² and the boundary flag; it supports checking a print crop without inferring infinite-patch frequencies. [Patch frequencies in rhombic Penrose tilings](https://journals.iucr.org/a/issues/2023/05/00/nv5007/index.html) |

The references informed geometry and scope. No figures, code, matching-rule markings or decorative patterns were copied.

## Four visual directions

| Direction | Page, geometry and material | Artist action and decision |
|---|---|---|
| Herbarium folio | Broad paper margins, large seed silhouettes at acute tips, warm stock, left-aligned serif specimen name | Pull an ink impression and compare specimens side by side. Selected and extended into three subject plates. |
| Architect's tracing overlay | Near-white drafting ground, faint grid and indices, tiny mono type, overlapping graphite transparencies | Align primal and dual construction. The labels would compete with the illustrated field on an A4 art print. |
| Frieze book | Long horizontal bands, narrow condensed titling at folds, interrupted motifs crossing accordion seams | Pan along one extended strip. A continuous strip would require multi-sheet trimming and assembly. |
| Star lantern | Radial tile islands around a hollow center, black stock, illuminated jewel tones and sparse perimeter text | Recenter a single rosette. The radial mask would remove the rhombi nearest the center of the selected crop. |

The selected system leaves the image rectangular to make its scale and tile ledger tangible. Samara bends a seed rib inside a leaf, with an awn on thin tiles. Soundings stacks curves with changing width and groups colors into a world-space sinuous field. Cleavage splits the long diagonal into a broad facet and angular stepped lines. Each edition has five ground inks plus detail ink/stock. The sheet uses millimetres for typography (15.5 mm titles, 2.8–3.1 mm captions) and linework (0.26–0.54 mm principal rules and strokes). The narrow footer records the count and actual register in the specific pull.

## Acceptance and limits

Three completed A4 plates, independently movable detail ink, finite coverage at shifted crops, controlled handling of singular input, reproducible geometry, ledger-to-SVG identity and a print-scale bar. The main uncertainty was whether cropped, offset duals could cover a rectangle without overlaps, gaps or missing boundary cells. The V0 crop, V1 ledger sum, internal shared-edge pairs and independent point ownership test address it. RGB ink swatches simulate separation visually. Physical color and printer registration depend on the printer, ink and stock.
