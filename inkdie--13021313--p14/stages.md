# Development evidence

## V0 — Can face ink and orientation produce a bounded route?

The spike used one 5×2 test plate, an adjacent ink pad, a physical face ID and a remote target. The pre-interface stopping condition was enumeration of exactly 24 orientations, a successful reoriented print and no route one step shorter. Run `node tests/v0.cjs`. It returns face 3 inked on the first eastward roll and a seven-roll witness EESWNWS. Its six shorter nonzero layers are retained in [the output](evidence/v0.json). That demonstrated the mechanism on a small fixture. It did not establish playability.

## V1 — Four authored plates and one complete browser loop

Implemented four bounded boards, a procedural press bed, a live cube net, independent per-plate working routes and bests, undo, reset, a plate library, and separately stepped live, best and optimal routes. `node tests/certify.cjs` checks every supplied plate. The shortest route lengths are 6, 10, 10 and 19. The fourth search expands 44,618 states through its first winning state. `node tests/orientation.cjs` checks all 96 directed rotations against independently rotated face normals.

Desktop and phone operation is exercised through the public controls by `python tests/browser.py /tmp/inkdie-captures`. It drives every plate, attempts a wall, reaches a roll limit, undoes, resets, goes through proofs, resumes after reload and recovers from a damaged save. The mobile run uses touch buttons and adjacent-tile tapping. Capture output is retained in [evidence/v1](evidence/v1). Difficulty is characterized by exact path lengths and constrained goals. No human difficulty study has been conducted. Independent review and any ensuing revisions belong to subsequent stages.

## V2 — Close independent V1 findings

The P06 owner found a frozen first roll with valid JSON containing `runs: true`, an unexplained dry-face arrival, and small mobile face labels. Validated both save maps as non-null, non-array objects before accepting the save. Recovered invalid data into a playable clean plate. A mismatched impression identifies the physical face and its current ink. A dry correct face tells the player to re-ink and return. On small screens the live press uses a tighter crop, a larger in-tile face ID and a 14px task line beside the board. Direction names in the cube net grew from 6px to 9.5px. Initials on pads now match Vermilion and Cobalt.

`python tests/revisions.py /tmp/inkdie-v2` tries five malformed values in each map on three viewport widths. Each case must recover, move east and survive refresh. It also tests dry NENEES, wrong-face ENEE and completed ENNESE. The 390px target face measures 13.80px (V1 4.59px) and 320px measures 11.55px (V1 3.85px). All showed zero horizontal overflow and page errors. See [measured results](evidence/v2/regressions.txt) and [dry-face feedback](evidence/v2/mobile-dry.png).

## V3 — Exact help from the player's position

The baseline proof viewer always begins at the starting square. After an experimental roll, a player needs to know whether the route remains possible within the budget. The new route check searches from the player's physical pose, six current ink colors, tile and impression count. A successful search gives the exact remaining distance. The optional hint identifies the first roll, the cell, the face that lands, and its ink or printing result. An unsuccessful bounded search explains that the player must undo or reset. Search yields after 512 expansions so the dialog can close during longer searches. Showing a result changes neither route nor personal best.

One example exposes the reason for tracking ink. After EW the player stands at the original location and orientation, but face 3 now carries vermilion. The six-roll continuation is NENEES. Those same six rolls from a fresh plate reach D2 with a dry face 3 and leave no completion within the remaining six rolls. A seven-prefix exhaustive depth-limited traversal confirmed the distances and the two negative answers. Additional checks covered all 49 prefixes across the four original optimal routes. Run `node tests/continuations.cjs`. See [output](evidence/v3/continuations.txt).

The browser test invokes Check my route after EW, reveals its northward hint, closes it and verifies the working route remains at two rolls. It then tests the impossible state after five EW cycles. The checks run on both supported input layouts before replaying all plates. The result is exact for these finite authored plate rules. The layout evidence uses Chromium's emulated mobile viewport.
