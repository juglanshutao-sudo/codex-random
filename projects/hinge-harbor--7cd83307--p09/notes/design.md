# Mechanics and design study

For puzzle players who enjoy planning under asymmetric controls, a clockwise move costs one turn; undoing its physical effect with the same control costs three. Undo in the interface edits an attempt for free. A two-move opening gives players a short route to testing what the two shared slots do. This is a design hypothesis. We have no human playtest data.

## Sources read on 2026-12-01

| Reference | Concrete comparison and application | Remaining gap |
|---|---|---|
| [Simon Tatham, Twiddle](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/doc/twiddle.html) | Basic Twiddle rotates a 2×2 square around its shared corner. Left/right clicks select opposite directions. Our hinge fixes one direction per pivot and shows it directly on the pivot. Reverse graph edges are therefore distinct from legal moves. | Twiddle has configurable grid, rotation size, and optional orientation. Our eight authored two-row boards cover a smaller geometry. |
| [Simon Tatham, Sixteen](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/doc/sixteen.html) | Its number-order goal and arrow controls make the state and operation legible. A move wraps an entire row or column. Our number-order manifest stays fixed; only four locally adjacent positions move. Fixed letter shortcuts avoid navigating a cursor before each turn. | Sixteen offers several cursor/direct manipulation styles. A crate itself cannot be dragged here; the handle owns the move. |
| [CP-Algorithms, Breadth-first search](https://cp-algorithms.com/graph/breadth-first-search.html) | BFS discovers minimum edge count on an unweighted directed graph. Search backward from the solved arrangement, rotating each pivot against its arrow, then walk forward along legal moves that reduce distance. An independent forward BFS implements the local coordinate permutation separately. | Every hinge costs one turn. These certificates do not accommodate turn-dependent or weighted moves and do not certify human difficulty. |

No source code or artwork from the references is included. All interface geometry, harbor mark, crate ribbing, nautical linework and arrows were drawn for this project with HTML, SVG and CSS. Fonts use local system fallbacks. Runtime has zero external package or service dependencies.

## Four compositions considered

| Direction | Typography and material | Interaction implication | Decision |
|---|---|---|---|
| Harbor chart | Fine mono labels over a pale sea-green graticule, cargo indicated by sparse plotted points | Precise coordinates but unhelpful distance between shared cells | Retain linework only at the deck perimeter. |
| Printed port manifest | Large condensed heading on paper, dense mint/ochre boxes, inked rules | Checking a numbered target is easy; paper alone gives little sense of four-crate rotation | Use this as the reference surface beside the basin. |
| Machinery plate | Slanted hazard paint, deck rails, corrugated boxes, handles physically centered on seams | The location of each force is visible inside its group of four | Primary direction. Use high-contrast directional arrows and persistent letters. |
| Night signals | Dark field, circular illuminated flags, ample spacing, large digital counters | Moving indicators could obscure the distinction between cargo and target | Reject the signalling metaphor; keep status static and dock numbers visible. |

A full-size deck occupies the left panel; the manifest moves below the deck on compact screens. A focused or hovered handle outlines its four affected crates. The movement animation follows each stable cargo identity and is disabled with reduced motion. Tiny crate serials are decorative duplicates of the much larger cargo number. Docked cells gain a check mark. The palette repeats after four cargo colors; numbers carry the identity.

Used the Codex Designer native design-methodology and wish-toolkit guidance and the tactile-paper example as references. Browser verification used installed Playwright with Chromium. No third-party UI templates, fonts or images were bundled.
