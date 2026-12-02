# Design decision and test contract

Owner P10 / 20261202-a9f31e. Map illustrators author repeatable small maps where pinned landmarks must survive the solver. The editing unit is a square with four independent edge labels. A drawn watercourse offers an immediately visible proof when two edges fit.

| Direction | Composition, type and material | Interaction and trade-off |
|---|---|---|
| Naturalist's field atlas | Wide cream engraved map with coordinate rulers, dark forest masthead, serif plate title. Compact specimen catalog at the side. | Choose a specimen and pin it on the sheet. Traced riverbanks express compatibility at reading size. Selected. |
| Railway dispatch board | Dark occupied-track schematic with straight neon routes, narrow condensed type and no illustrative detail. | Signals reveal open ports; ideal for diagnosis, weaker for exporting art. |
| Ceramic sample shelf | Big patterned ceramic squares on a spacious clay ground, clustered collection before the board. | Shuffle and place physical pieces; glaze and seams compete with cross-tile features. |
| Proofing light table | Near-white isolated map, translucent registration overlays, mono technical labels and floating edge controls. | Excellent for exposing four-sided rules; leaves less room for visible library editing on small screens. |

The atlas uses evergreen for controls, sepia for ground, lapis-teal for water, rust for tracks and errors. Direction names accompany color. Browser serif/sans/mono fallbacks keep local file use offline. A title, pinned-cell count, legend, coordinate grid, specimen picker and pin brush give every prominent element a job. No animation is required to read or reproduce a map.

## V0 contract, before implementation

Run an independent row-major enumerator on at least 200 small random libraries with and without pins. Reject the engine if feasibility ever disagrees, a returned map misses a pin or mismatches a shared edge, a fixed seed changes results, or backtracking cannot recover a seeded dead end to a valid map. Include an unsatisfiable pinned pair that can be localized and an explicit interrupted run distinct from an impossibility proof. Stop the spike when these tests pass or reduce scope and report failures. V1 must also render a distinctive original sample, edit four sides, apply and release pins, reopen a project through the file control, export readable standalone SVG, recover from invalid input and work on narrow screens.
