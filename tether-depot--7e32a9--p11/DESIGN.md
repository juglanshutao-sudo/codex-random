# Design and iteration

The difficult early question was whether a short local path rule could preserve winding without a continuous rope simulation. V0 tests separate a free one-cell square from a pillar orbit. The former reduces to no cable after a full circuit, while the latter consumes eight edges and only pays them back by retracing. A blocked push must leave both systems unchanged.

Four interface directions considered:

1. An overhead industrial floor plan with one bright cable, a separate segmented spool and quiet material colors. Selected because all turns, goals and the remaining budget stay directly legible.
2. A paper shipping manifest with board cells stamped into a ledger. It gives cargo and replay high prominence but weakens path contrast.
3. An isometric loading scene with projected depth and column shadows. The mechanical setting is clear, at the cost of hiding rope segments behind stacks.
4. A switchboard with small geometric gates and a radial spool. This emphasizes rules but makes crates and passage width more abstract.

The selected style follows the Codex Designer wish workflow. It uses an editorial masthead and a compact controls column, with an overhead plan and manually drawn crate and loading symbols. Mobile stacks the plan and touch control panel. The two Chromium screenshots were opened and visually checked after the real flows.

| Phase | Change and evidence |
| --- | --- |
| V0 | Built rules and solver after recording the failing test run. Independently instrumented test cases verify open-square contraction, pillar loop preservation and unwind. |
| V1 | Four original bays, budget-certified solver, playable controls, persistent clears, checked replay and browser evidence. |
| V2 | Fixed an independently reproduced replay roundtrip problem. Successful live runs and imports now share a 10,000-move limit. The board header exposes the budget, with the touch pad next to the board. |
| V3 | Versioned room-aware replay codes, validation before state replacement, and a fifth bay whose 36-move shortest solution uses eight rope edges. Existing raw replay strings remain accepted. |
