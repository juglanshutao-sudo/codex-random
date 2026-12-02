# Marble Parish · Development record

## V0 · Can a local solver explain failed endpoints?

A wrong-endpoint rejection must have an independently checkable witness. A matching position class requires a separate exact search. Success required agreement against a coordinate-based breadth-first enumerator on every nonempty occupancy and one-marble endpoint of a six-hole bent board. The production engine uses bit masks, row reduction over GF(2), and depth-first search with failed-position memoization. The baseline uses coordinate pairs, midpoint checks and a breadth-first queue.

`node evidence/spike.mjs` verified all 378 occupancy/endpoint pairs. The invariant excluded 354; another 14 were unreachable even though the signatures agreed. The baseline and solver agreed on all 378, and every returned solution replayed legally. V0 covers one small board. Campaign curation, interaction, save recovery and printed material needed separate evidence.

## V1 · Five playable sites, a saved game and a paper plate

Added five seeded reverse-grown positions, bit-mask legality through the playable UI, hints and coordinate solutions, undo, restart, save replay, single-target parity witnesses, exhaustive-search explanations, custom diagram import, and print CSS for the opening puzzle. A complete campaign takes 50 jumps. A legal losing opening exists on every plate. Move-count lengths increase; perceived difficulty is unmeasured.

`node verify.mjs` replayed all routes, checked parity at each step, rebuilt the original diagrams and tested import, jump and budget boundaries. Opening winning/losing counts by plate were 4/2, 3/2, 4/2, 3/3, 7/2. `python evidence/browser.py --output /tmp/marble-parish-check` completed all five plates, reopened saved positions and replayed a custom board in Chromium. The Gatehouse → B1 contradiction exposes a witness without performing DFS. Cloister Court → B4 shares its position class and has no route in 1,152 searched positions.

Opened the actual 1280 × 820 and 390 × 844 screenshots. Initial review found a plate denominator of six, a glyph missing in the study link, and awkward wrapping in the mobile toolbar. Fixed the denominator, removed the glyph, and kept the mobile header on one line. Repeated the full browser flow and re-opened both captures. A4 PDF inspection with pdfinfo and pdftotext confirmed one page, the correct plate number, opening coordinates and six writing slots. Desktop and mobile captures in this directory show the live board and a touch selection respectively. These are author checks; independent review belongs to the later stage.

Potential deepening: distinguish winning from losing continuations at individual branching positions and count reachable singleton endpoints, so a player can compare strategies after a failed attempt. V1's first-route search answers only one endpoint at a time.

## V2 · Terminal-state recovery

The independent reviewer reproduced two misleading messages and a 5 px horizontal overflow at a 320 px viewport (batch review P14-visual). The current position now names both the surviving and required coordinates for a wrong-end singleton. An immobile imported opening offers a direct Edit this board control and actionable study/switch directions. Undo guidance appears only with a preceding jump. Terminal outcomes also stay visible after tapping a stranded marble. Narrow-screen masthead controls use a shorter print label.

The V2 verification now imports both reviewed positions in a 320 × 700 touch viewport, opens the direct editor from the stranded A1 position, plays the C1 wrong-end finish, and successfully undoes it. The document fits the viewport at 320 px.

## V3 · Compare branches at the board

V1 could show one route to one requested endpoint. Compare jumps now computes each legal next jump's attainable singleton endpoints using shared subproblem results and parity pruning. It shows the actual finish set, marks the jump relative to the marked goal, and lets the player execute a chosen branch through the same move recorder. The budget is shared across branches. Confirmed paths and parity exclusions keep their meaning when the search reaches the limit; unresolved endpoints remain undetermined.

`node evidence/branches.mjs` checked 32 opening branches across the campaign against a separate character-board breadth-first enumerator, plus three terminal fixtures. The five starting positions respectively admit 1, 2, 2, 1, 2 singleton endpoints. At 22 holes a real 60,000-expansion cutoff retained two confirmed winning branches and returned one undetermined. Smaller forced budgets exercised 36 partial reports. See branch-results.txt for counts. The browser ran both winning B3→D3 and losing B3→B5 from Orchard Steps, checked each outcome with independent single-target analysis and verified the hard import's bounded result. It also used the comparison action at 320 px. Desktop and small-screen screenshots are in branches-desktop.png and branches-mobile.png. The result table scrolls on short displays.

The comparison establishes reachable endpoints and example next jumps. It does not count the number of distinct winning jump sequences. The deterministic budget can give earlier branches more exploration. Each partially analysed row labels only the outcomes it confirmed.
