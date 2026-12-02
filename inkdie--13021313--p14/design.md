# Press bed design

A puzzle player chooses a plate, identifies the next printing face, steers it onto an ink pad, and carries the orientation to an ordered mark. The board and the unfolded orientation diagram must agree throughout. The two engineering risks were mixing up a physical face and its current spatial role, and creating attractive targets unreachable in the available moves. Persistent IDs and independent rotation checks address the first. Machine-verified, manually authored goals address the second. The design uncertainty was whether a short introduction could support later face replacement. The first plate uses one ink and one goal. Plate three specifically requires the same face in two colors.

The acceptance threshold is four solvable ordered puzzles with exact shortest witnesses, reloadable progress, reversible re-inking, an intact working game after replay, and usable desktop and small-screen controls. Assets, geometry and levels are original. The implementation uses native HTML/SVG/CSS/JS. Tests use Node, Python, Chromium and Playwright.

| Direction | Composition, material, motion and tradeoff |
|---|---|
| Relief press | Ivory editorial sheet, a large green-black press bed, cut vermilion ink pads, dashed registration marks, a physical cube and compact net. Selected because a roll reads as a change in contact surface. |
| Puzzle-box cutaway | Isometric wood case with brass hinges and an exploded block diagram. Physical depth would obscure the exact cardinal neighbor of a tile. |
| Blueprint drafting table | Full-bleed dark blueprint, line geometry, dimension strings and a technical mono hierarchy. Strong geometry but thin marks compete with ink color and goals. |
| Children's stamp album | Oversized colorful stickers on two facing pages, rounded lettering, draggable tiles. Attractive physical marks, but dragging implies translation without a quarter turn. |

The press bed remains the largest object. Position, ink, target and physical face are visible simultaneously. A light paper rail lists order and current pose. Goals show both sequence numbers and named inks in the order list. The board uses geometry, printed face numbers and coordinate labels. The original procedural vector art scales with the interactive grid. System serif and sans-serif fonts avoid network dependency. The motion-free board supports reduced-motion use.

## Sources examined

- [Simon Tatham, Cube manual, chapter 4](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/doc/cube.html). Read the quarter-turn controls and bidirectional color-swap rule. Here fixed pads overwrite the contacting physical face, regular tiles retain ink and marks test an ordered face-and-color pair. Tatham also offers additional polyhedra and generated puzzles. Inkdie uses four authored cube boards.
- [Eric Weisstein, Octahedral Group, MathWorld](https://mathworld.wolfram.com/OctahedralGroup.html). Compared the 48-element full symmetry group to the 24 proper rotations. The block rolls through the latter, which the geometry test enumerates.
- [CP-Algorithms, Breadth-first search](https://cp-algorithms.com/graph/breadth-first-search.html). Compared unit-edge shortest paths and predecessor reconstruction. The graph here must preserve physical inks and order as well as position and pose. A general search description does not validate our transition rules, so they also receive a geometric check.
- [Codex Designer, native Wish branch, commit 8485e3b](https://github.com/juglanshutao-sudo/codex-designer/tree/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3). Read SKILL.md, design-methodology, wish-toolkit, craft-patterns and the full Wish prompt. Used four visual directions, one selected mechanism-led interface and actual desktop and phone captures. Source pages were consulted for methods. No reference assets or code were imported.
