# Designing Latch Garden

The player needs to read one room, predict which routes will survive a plate, and recover freely from a wrong step. Entering a pressure plate toggles a family of gates, so stepping off the plate must leave the new state visible. A history entry contains both keeper coordinates and the gate mask.

## Four directions considered

| Direction | Composition and feedback | Decision |
| --- | --- | --- |
| Specimen cabinet | A horizontal field-book spread. A short, typeset chamber entry sits opposite a moonlit pixel diorama. Stone, keeper, plate, gate and flower read as objects in the same world. | Selected. A player can compare a plate in the margin with a gate in the scene while still seeing every walkable tile. The phone stacks the entry over the same whole room. |
| Glasshouse elevation | A tall narrow greenhouse with three shelves, ironwork and vertical paths. Pull chains along the outside indicate the active gate family. | Scrolling or scaling down would split destination and source on shorter screens. Side elevation also complicates north/south input. |
| Countertop peg garden | A single tilted toy on a neutral tabletop. Brass pegs sink to open a channel. Controls sit at the four corners of the physical toy. | Attractive hinge motion, but perspective makes adjacent cells and orthogonal directions harder to read at phone size. |
| Irrigation wiring sheet | White orthographic diagram, monospaced margin, thin family wires and small flip-state lamps. Paths highlight as a single circuit. | Makes links explicit, but crossing paths and three sets of links compete with the keeper. The botanical setting would become incidental. |

The ink, paper, and small rose-colored accents belong to the field-book surround. The playfield uses dark planting, lighter stones, a small keeper carrying a lit lantern, and family-specific colors plus marks. A closed thorn barrier fills the tile while open stakes leave its middle clear. The stage title uses the local serif stack and companion labels use the local sans and mono stacks. The original 384 × 236 raster scales with nearest-neighbor sampling. The terrain is deterministic for a given chamber. The scene has no timers or mandatory animation. A native modal contains guide, progress and result controls. The board offers a focusable application view with coordinates and adjacent tile descriptions for keyboard exploration.

## Comparable works

Developer-published descriptions were inspected on 1 December 2026. The comparison covers the stated mechanisms and design targets. No commercial build was played in this evaluation.

- **Patrick’s Parabox.** The developer describes over 350 hand-crafted rooms, with each room guiding the player toward a new consequence of recursion. Latch Garden similarly assigns a distinct lesson to each chamber. Its six-room sequence covers one persistent mechanism, opposed gates and combinations of three families. It has neither the scale nor the recursive geometry of Parabox. [Developer site](https://www.patricksparabox.com/)
- **Baba Is You.** The developer’s description explains how manipulable rule blocks let players inspect and modify how objects interact. Here the visible rule is a family-specific pressure plate, and the same mark appears on its gates. The rule vocabulary is fixed. The player changes group state instead of constructing sentences. [Developer’s description](https://store.steampowered.com/app/736260/Baba_Is_You/)
- **Sokobond.** The developer-publisher describes more than one hundred molecule-making puzzles and explicitly welcomes players without chemistry knowledge. Latch Garden pursues that low entry cost through a three-object field key, shared plate/gate glyphs and a room that requires a single switch visit. The player learns three fixed families, with six chambers and no chemical simulation or soundtrack. [Publisher’s description](https://store.steampowered.com/app/290260/Sokobond/) · [Official site](https://www.sokobond.com/)

The Codex Designer native entry, design methodology, craft patterns and daylight editorial example informed the four directions and control checks. The existing Python browser tools were used directly for input and image capture. [Pinned Designer sources](https://github.com/juglanshutao-sudo/codex-designer/tree/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3)

## How the rooms were chosen

The first room was laid out directly. For later rooms, the author drew connected terraces with deliberate loops and pinch points, then sampled placements from fixed seeds. The first pass maximized route length, but long routes could include a flower family that the player could skip. A second pass capped the search at 22,000 placements per footprint and rejected arrangements that could still clear after disabling any family. For the final three rooms it required that returning to a plate be unavoidable. Two candidate placements were retained where available and one was chosen for the final set. `python3 checks/author.py` replays the bounded candidate search. The shipped browser always uses the same six layouts.

The independently implemented search and the actual browser runs establish solvability and structural requirements. Completion time, perceived challenge and whether first-time players infer the rules unaided remain unmeasured.

## Making a solved walk inspectable

The fourth through sixth chambers require repeat plate visits. A final step count cannot show which returns were needed. The route journal retains the ordered directional inputs, rebuilds the keeper position and gate mask at each step, and indexes changes in the mask. A player can now skip directly between those changes or inspect the stones between them. The result pairs the observed route length and flip count with their separately proved minima. In First Bloom, an extra pair of visits to the rose plate produces two more flips and four more moves, all inspectable in the journal.
