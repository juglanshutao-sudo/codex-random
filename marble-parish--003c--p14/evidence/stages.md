# Marble Parish · Development record

## V0 · Can a local solver explain failed endpoints?

A wrong-endpoint rejection must have an independently checkable witness. A matching position class requires a separate exact search. Success required agreement against a coordinate-based breadth-first enumerator on every nonempty occupancy and one-marble endpoint of a six-hole bent board. The production engine uses bit masks, row reduction over GF(2), and depth-first search with failed-position memoization. The baseline uses coordinate pairs, midpoint checks and a breadth-first queue.

`node evidence/spike.mjs` verified all 378 occupancy/endpoint pairs. The invariant excluded 354; another 14 were unreachable even though the signatures agreed. The baseline and solver agreed on all 378, and every returned solution replayed legally. V0 covers one small board. Campaign curation, interaction, save recovery and printed material needed separate evidence.

## V1 · Five playable sites, a saved game and a paper plate

Added five seeded reverse-grown positions, bit-mask legality through the playable UI, hints and coordinate solutions, undo, restart, save replay, single-target parity witnesses, exhaustive-search explanations, custom diagram import, and print CSS for the opening puzzle. A complete campaign takes 50 jumps. A legal losing opening exists on every plate. Move-count lengths increase; perceived difficulty is unmeasured.

`node verify.mjs` replayed all routes, checked parity at each step, rebuilt the original diagrams and tested import, jump and budget boundaries. Opening winning/losing counts by plate were 4/2, 3/2, 4/2, 3/3, 7/2. `python evidence/browser.py --output /tmp/marble-parish-check` completed all five plates, reopened saved positions and replayed a custom board in Chromium. The Gatehouse → B1 contradiction exposes a witness without performing DFS. Cloister Court → B4 shares its position class and has no route in 1,152 searched positions.

Opened the actual 1280 × 820 and 390 × 844 screenshots. Initial review found a plate denominator of six, a glyph missing in the study link, and awkward wrapping in the mobile toolbar. Fixed the denominator, removed the glyph, and kept the mobile header on one line. Repeated the full browser flow and re-opened both captures. A4 PDF inspection with pdfinfo and pdftotext confirmed one page, the correct plate number, opening coordinates and six writing slots. Desktop and mobile captures in this directory show the live board and a touch selection respectively. These are author checks; independent review belongs to the later stage.

Potential deepening: distinguish winning from losing continuations at individual branching positions and count reachable singleton endpoints, so a player can compare strategies after a failed attempt. V1's first-route search answers only one endpoint at a time.
