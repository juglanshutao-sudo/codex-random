# Build diary
## V0 • finite tide graph
Risk before the spike: deduplicating only by coordinate can discard a useful later tide. Acceptance: a three-cell single-file gate forces a wait; a drop visited before collection stays open on the manifest. A run must terminate even when a gate never opens. Stop if breadth-first search cannot solve the small campaign in memory.

Implemented odd-row pointy hexes with six moves and wait. Arrival advances phase, then enforces the landing restriction, then collects and delivers. Every search node includes position, phase, picked and delivered masks. Initial campaign probe via Node returned optimums 7, 8, 15, 14 and 26. The second chart allowed a scenic detour of equal length to a wait. Retained both solutions for experimentation.

## UI decision
Compared four directions before building: a bound tide atlas with linen paper, dark serif titles, broad green sea and inked symbols; a bright sorting-office pigeonhole wall with box labels and limited room for the chart; a midnight radar dial with luminous shallow-water tracks and weak parcel differentiation; a folding papercraft archipelago with raised islands and occlusion on phones. Chose a tide atlas. Its waterlines and tidal-flat hatching decode the changing terrain while the margin acts as the postmaster’s manifest. Main reading order is chart, manifest, tide phase. Static symbols have shape and text equivalents. The palette uses sea green, ferric red, charcoal green and buff paper.

## V1 • coastal campaign and certificate
Implemented five playable charts, marks for pick-up/delivery, next-tide landing rings, undo and next-step hints, per-chart persistence, route-file exchange and finish certificates. Added tests for gate waiting and unreachable goals, an early visit to a destination, illegal actions and completed-state behavior.
* Ran `node tests/rules.js`. All five optima reproduced; exhaustive pre-goal state counts were 81, 100, 525, 401 and 3531. See evidence/rules.txt.
* Chromium initially blocked file-scheme navigation. The reproducible browser test now serves only this project on an ephemeral loopback port. `python tests/browser.py` exercised keyboard travel, invalid clicks, wait/undo, restore, completion, download/import and phone touch. See evidence/browser.txt and demo/saltmere.json.
* Opened both real screenshots. The start, first legal landing, pickup and flag occupy the chart’s horizontal axis. At 390 px width the chart stays intact and its tappable cells fit the screen. The status and hint text below the manifest can be off-screen on a phone. A later revision should bring feedback beside the move controls and make exported routes easier to replay turn by turn. This was an author inspection.
