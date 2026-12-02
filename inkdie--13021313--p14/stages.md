# Development evidence

## V0 — Can face ink and orientation produce a bounded route?

The spike used one 5×2 test plate, an adjacent ink pad, a physical face ID and a remote target. The pre-interface stopping condition was enumeration of exactly 24 orientations, a successful reoriented print and no route one step shorter. Run `node tests/v0.cjs`. It returns face 3 inked on the first eastward roll and a seven-roll witness EESWNWS. Its six shorter nonzero layers are retained in [the output](evidence/v0.json). That demonstrated the mechanism on a small fixture. It did not establish playability.

## V1 — Four authored plates and one complete browser loop

Implemented four bounded boards, a procedural press bed, a live cube net, independent per-plate working routes and bests, undo, reset, a plate library, and separately stepped live, best and optimal routes. `node tests/certify.cjs` checks every supplied plate. The shortest route lengths are 6, 10, 10 and 19. The fourth search expands 44,618 states through its first winning state. `node tests/orientation.cjs` checks all 96 directed rotations against independently rotated face normals.

Desktop and phone operation is exercised through the public controls by `python tests/browser.py /tmp/inkdie-captures`. It drives every plate, attempts a wall, reaches a roll limit, undoes, resets, goes through proofs, resumes after reload and recovers from a damaged save. The mobile run uses touch buttons and adjacent-tile tapping. Capture output is retained in [evidence/v1](evidence/v1). Difficulty is characterized by exact path lengths and constrained goals. No human difficulty study has been conducted. Independent review and any ensuing revisions belong to subsequent stages.
