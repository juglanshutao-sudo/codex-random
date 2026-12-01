# Bell Orchard · design record

A short solo logic game for a player who likes a compact daily puzzle. Ringing a bell advances its own tone and the tones of its immediate neighbors. Reconstruct the ordered target chord within a limited number of rings. Each completed grove opens the next, with exact par, undo and recoverable local progress. Sound is an optional rendering of the state.

## Comparative study

Read on 2026-12-01.

| Work | Detail observed | Decision and deliberate difference |
| --- | --- | --- |
| [Simon Tatham, Flip](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/doc/flip.html) | The manual explicitly describes showing a move’s affected cells and keyboard navigation. | Preview neighboring bells on focus and hover. Replace binary uniform goals with three-tone chords and budgets. |
| [Nicholas Rougeux, Making of The Color Printer](https://c82.net/blog/making-of-the-color-printer) | The digital edition puts plates beside their explanations. Engraved and solid regions let a single ink produce multiple values. | Draw the orchard as a limited-ink plate. Give each tone its own marking and write its name beside the specimen. |
| [USDA Pomological Watercolor Collection](https://archivesspace.nal.usda.gov/repositories/4/resources/651) | The collection describes individual grower specimens painted for lithographic reproduction, typically with identifying information on each sheet. | Each level is an illustrated specimen with its own title, identifier and target. The specimen itself is playable. |

No source artwork, puzzle instances or source code is included.

## Four directions

| Direction | Form, type and interaction | Trade-off |
| --- | --- | --- |
| Orchard woodcut | Botanical branches above three richly colored enamel bells. Oat paper, ochre sky, ink outlines, large editorial serif and compact instrument labels. | Strongest correspondence between neighboring fruit and neighboring tones. Gives the puzzle a distinct identity. Selected. |
| Campanology workshop | Orthographic steel tooling, pale blue drafting grid, condensed sans and measured cross sections. | Precise, but shows fabrication better than state transitions. |
| Night constellation | Suspended constellations, midnight blue ground, radial branches, narrow white type and generous orbital space. | Shifting spacing makes nearest-neighbor boundaries difficult to read. |
| Music-roll loom | Warm monochrome punched strips, slab type, linear roll and advancing playhead. | Strong for recorded playback, but implies temporal order for commutative moves. |

## Feasibility probe

Budget: one 3–6-bell comparison with two independent solvers, stop if they disagree. A breadth-first search enumerated reachable chords from zero. Exhaustive ternary press vectors independently minimized move sums. Results matched for every reachable chord: 27/81/81/729 for 3/4/5/6 bells, maximum distances 6/8/6/12. Five-bell paths have only 81 reachable states of 243, so all authored targets are generated through known legal moves. Keep the fast exact search for live hints. See V0 verification for reproducible commands.

Additional product comparisons:

- Read the publisher's feature description for [Hexcells Infinite](https://store.steampowered.com/app/304410/Hexcells_Infinite/). It pairs handcrafted levels with generated boards. A fixed catalogue has little replay depth once learned. The V3 target is a reproducible encore challenge with verified par.
- Read the upstream [2048 game manager source](https://github.com/gabrielecirulli/2048/blob/master/js/game_manager.js). It restores the board, score and terminal flags and updates the high score separately. Store each grove's legal move history and reconstruct the current board from the starting state; test that a replay survives reload and a restricted storage environment still plays.

## Acceptance and boundaries

Owner: P05 project lead; write scope is bell-orchard--e903cee0--p05. The complete route is first grove → press or request an exact next move → match the target within the allowance → unlock the next grove → finish the catalogue. A player can undo after running out of rings and return to an unfinished grove. Accept when the solver matches an independent oracle, the six levels can be completed in-browser, score and moves survive reload, and the end state and smallest supported control layout have been inspected. Runtime requires modern browser JavaScript and a static HTTP server. Browser-side audio is optional. The project is an exploration in playable display and finite-state reasoning; no market claim is made.
