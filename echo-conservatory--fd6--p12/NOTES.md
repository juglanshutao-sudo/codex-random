# Development record

## V0 — 2 December 2026

Hypothesis: a finite follow-up echo can make waiting a positional decision. The one-dimensional probe enumerated eight three-beat input strings under a two-strike budget. When the creatures were ordered toward each other every legal strike sequence jammed at the crossing. Reversing that initial ordering made PWW land at (2,6) and PPW at (2,7). Waiting kept the newt outside the trailing echo’s range. Repeating a pulse woke it. This ruled out building a campaign of one-bell crossing corridors and motivated branching passages and more than one source. [Probe](tools/probe.py) · [Recorded output](evidence/v0.txt)

## Four presentation studies

| Direction | Layout, material and interaction | Consequence for a turn |
|---|---|---|
| Cave journal | Warm paper, serif chapter headings, a sequence of entries over tiny indented sketches. Players turn pages between beats. | Good for the growing garden, but hides the previous coordinates during comparisons. |
| Survey telemetry | Blue-black screen, two aligned green and amber tracks with synchronized counters. Each organism gets its own column. | Shows differential responses at a glance, but a 39-column wrap splits the joint collision. |
| Mirrored dials | A dark circular instrument with a central bell and outward amber and inward pale rings. Reach is radial. | Implies geometric distance through a rock wall. Giving it sufficient cave topology would duplicate the board. |
| Stacked field survey | A single lettered ground plan above a light-on-dark text ledger, with moth, newt and bells distinguished by both glyph and color. The input prompt stays under the forecast. | Chosen. A player can match a wish and a destination to the same shared map. In monochrome all coordinates survive. |

There is no animation or timer. Each redraw follows a command, and the player controls when a forecast becomes a move. A narrow board reduces its cell stride. The separate habitat and bell lines retain information when a creature covers a goal or source. The palette is an optional terminal treatment. [Designer branch and methodology](https://github.com/juglanshutao-sudo/codex-designer/tree/feat/codex-wish-native)

## V1 — 2 December 2026

The seven fixed rock plans and source locations were drawn first. A reachability pass identified viable habitat pairs at different shortest-path depths. The first room permits an immediate joint move. Changing the starting positions in The Narrows from far corners to adjacent C2/C3 exposed a collision on the opening forecast. The final two rooms use different short-range and distributed-source constraints.

A separate implementation flattens the board, solves all-pairs distances with Floyd–Warshall, ranks possible steps independently and explores all budgeted histories using breadth-first search. It checks every reached action against the public transition function. It also reverses the order of the two intents on each comparison. The stored budget and echo distinguish states even when positions match. The reference found 18,740 states and 60,896 transitions across the campaign including 336 jam transitions. Compass Fern has one shortest tape; Last Canopy has eight. Unit cases check a swap, moving into a vacated tile, reflected unique choices, invalid journals, public replay, loss, undo, restart, save and fresh-process resumption. The fixed compass priority deliberately breaks rotational symmetry at ties. [Independent implementation](tools/audit.py) · [Per-room counts](evidence/reachability.csv) · [Public flow tests](test_game.py)

Real Xfce Terminal sessions received typed keystrokes on an isolated X11 display. ImageMagick captured the window pixels after the actions. The wide chamber shows a preview with both intended destinations and both actual positions; the 39-column chamber shows the fading echo in monochrome. The canopy capture walks the entire campaign. The first capture pass exposed a singular budget grammar error and excess blank rows. The second used tighter terminal geometry and corrected the budget line. The [capture driver](tools/capture.py) requires Xfce Terminal, X11/XTest and ImageMagick only for refreshing evidence. Run it in a private graphical session from this directory with `python3 tools/capture.py`. It takes keyboard focus on the display. [Exact actions and pixel hashes](evidence/capture.json)

## Comparisons and limits

- Into the Breach telegraphs hostile actions. Here a free forecast includes both wishes, a compass tie when relevant, and the resolved positions after a jam. Each action must be inspected separately. [Developer description](https://store.steampowered.com/app/590380/Into_the_Breach/)
- Baba Is You combines a small vocabulary into larger puzzles. These seven authored rooms combine two fixed species rules, varying source reach and echolocation. The player cannot rewrite rules. [Developer page](https://hempuli.itch.io/baba)
- PuzzleScript documents a phase boundary between applying rules and moving entities. Here sensing, conflict resolution and budget commit are separate and replayable. The engine covers one ecological rule set. [Turn rules](https://www.puzzlescript.net/Documentation/rules101.html)

The ecology is fictional. There is no real-time audio cue, procedural generator, or input deadline. The solver establishes puzzle reachability and minimum length. It cannot establish enjoyment or first-time difficulty. Reviews of play and image legibility are tracked independently of the author's audits. The renderer targets terminals at least 32 columns wide, with scrollback or about 30 visible rows for later rooms. Tested with Python 3.12.14 on Linux.

V2 independent blind play restored Silt Stair in three actions. Review found two singular forms in the hint and replay and a prompt that ran into the next screen when replaying piped commands. The CLI now prints singular quantities correctly and emits the interactive prompt only on a terminal input.

V3 the batch lead added an optional choice survey, supplementing the single optimal hint with a forecast of whether each other move leaves a feasible path. The initial chamber test exercises the survey, preserves the same one-beat hint and verifies prompt-free transcript output. Seven tests passed. The primary campaign and saved replay format are unchanged.
