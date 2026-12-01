# Design record

The coordinator registered the game after a batch-level comparison. Its risk was mechanical: if holding the gate were always good enough, the season would be decorative. V0 used five fixed seeds, three legal policies, a finite budget and one-watch lookahead. Stop if the forecast policy shelters no additional arrivals in aggregate. All five cases gave a positive margin against holding. The choice of seeds supports a playable case, not a general optimality claim. [Probe output](../evidence/v0.txt)

## Four visual directions

| Direction | Composition, typography and material | Decision |
|---|---|---|
| Reserve survey | Wide layered contour map, small lettered field labels, warm stock, serif titles and dark green operating panel. Water extent and open space are visible as a continuous landscape. | Selected. Three coordinates align the map with flock capacities. |
| Mechanical cutaway | Side-on sluice section in graphite and pale cyan, engraved numerals, close-set mechanical stops and waterline. Dragging the gate could reveal hydraulic changes. | The gate would take the space needed to compare flocks. |
| Night observatory | Near-black screen, sparse circular radar rings, bright flock tracks and condensed sans. Incoming dots could converge as the tide landed. | Counts and consequences are harder to scan during movement. |
| Migration card table | Three large vertical specimen plates, heavy painted edges, cream field, warm accent and generous spaces for token piles. | Species would read well, but the shared water level would be split across three places. |

V1 uses one page with one planning action. The persistent dark console separates the tentative decision and exact shelter prediction from the printed terrain. On narrow screens, the map precedes the gate and the next-watch count follows the specimen row. Disabled options represent real budget limits. Forms and help use native dialogs. The atlas changes one of five terrain states instantly. There is no timed input or animation. Body typography uses local serif/sans/monospace fallbacks; no font fetch is required.

## Three reference comparisons

Read on 2026-12-01. Scope was first-party game descriptions, not installations or hands-on play.

| Work and observed detail | Specific comparison and check |
|---|---|
| [Into the Breach, developer description on Steam](https://store.steampowered.com/app/590380/Into_the_Breach/) describes readable, telegraphed attacks and procedural runs. | Give the exact outcome of a tentative setting before commitment, show the next watch, hold the seed constant during replay. Check a preview against the awarded score. |
| [Mini Metro, Dinosaur Polo Club](https://dinopoloclub.com/games/mini-metro/) ties a route drawing to a growing system with limited resources. | Keep the constraint visible when adjusting the map. A gate move changes capacities and wet area together. Compare the starting map and a drain preview, then exhaust the budget in the model. |
| [Wingspan, Stonemaier Games](https://store.stonemaiergames.com/products/wingspan) describes habitat actions, bird combinations and a defined four-round scoring horizon. | Three original bird drawings connect arrival counts to distinct habitats. A watch limit leads to a score and a recoverable per-watch record. Play through eight watches in Chromium and inspect the report. |

Original assets: five seeded, rasterized maps built by art/make-map.py from curves, modeled elevation, contour bands, grain and hatch marks; three original Canvas specimen drawings in birds.mjs. Blackwater is a fictional survey plot. Capacities, tides and bird counts are gameplay abstractions. All artwork and data are authored here. No third-party assets bundled.
