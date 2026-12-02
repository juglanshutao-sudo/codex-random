# Die Atelier · design and evidence

## Scope and risk

This is an experience-led solo game. The question is whether physically replacing one of six faces produces a decision that can help and hurt depending on the order. The project succeeds if distinct refits can win a campaign, changing a socket alters exact odds, and a saved run can be reconstructed across its entire decision history. It requires a modern browser and static host. The pure rules also run under Node.

## Four visual directions

| Direction | Composition and interaction | Decision |
| --- | --- | --- |
| Bench and commission docket | Ink-green drafting mat with two large cast objects, ivory engravings, warm paper order sheet, serif titles and mono socket labels. The order sits beside the roll. | Selected. The physical die and the client order stay visible together. |
| Printer's specimen sheet | Spacious white sheet, heavy numeral, regimented black letterpress cells. Choose faces by stamping narrow columns. | Excellent counting, weak distinction between a roll and a socket. |
| Maritime orrery | Indigo field, brass radial scales, die as rotating planet, orders around the rim. | Strong cyclic metaphor, poor wrapping and small touch targets on phones. |
| Apron-pocket workshop | Dense stitched pockets, soft clay-colored felt surfaces, hand-lettered headings, drag parts to a tool. | Tactile, but drag obscures before/after comparison and increases keyboard cost. |

The bench uses a serif for order names, a mono label for seed and socket IDs, and system sans for actions. All decisions have native buttons. Color accompanies a material name or pattern. The game is turn-based with no timed actions or animation. On small screens the order moves above the tray and its decorative illustration yields space to the targets. The pair, remaining supply and allocate/melt controls stay available.

## Three mechanism references

Sources inspected 2026-12-02. The comparisons concern specific published rules and descriptions. No claim of playing the commercial products is made.

| Work and material inspected | Mechanism retained as a design benchmark | Actual response and gap |
| --- | --- | --- |
| [Dice Forge, Libellud](https://www.libellud.com/game/dice-forge/), particularly “How to play,” component list and the removable-face description | A face purchase permanently changes future resource rolls. The material effect is visible on the object. | Six numbered sockets each have their own persistent material face. The tray renders those actual faces. Before installing, a forecast compares the complete remaining order book. The game has five face types and one die, leaving out the reference's larger market, two-die combinations and opponents. |
| [Sagrada, Floodgate Games rulebook](https://floodgategames.com/Sagrada/Sagrada-Rules-Floodgate-Games-SA01.pdf), pp. 3–4, placement restrictions and solo rules | The solo player drafts part of a roll and can spend dice on tools. Opportunity cost connects a present choice with the solo end condition. | Every pair gives one delivery or one shim. The charter counts seals while points recognize partial work and reserve. The workshop has two material constraints and no spatial adjacency puzzle. |
| [Dicey Dungeons developer press kit](https://terrycavanaghgames.com/dice/presskit/desktop/index.php) and [Bump on the official wiki](https://wiki.diceydungeons.com/doku.php?id=equipment%3Abump), including the six-to-six-plus-one edge case | Dice input, a rule attached to equipment, and an explicit transformed output make a choice legible. Different character systems support replay. | Twin and prism faces show capped delivery in the actual action button. Exact pair knowledge updates the seal probability. There are no chained equipment effects, classes or combat progression. |

The experience goal is a short solo probability puzzle. These sources establish precedents for the mechanisms. They do not establish market demand.

## Iteration record

**V0 — Can two permanent replacements reverse their ranking?** Before making the UI, implement the seeded rules and finite-horizon odds and compare replacing F1 on the stock die. For 3 brass + 1 glass in four pairs, twin brass seals with probability 0.81530 and twin glass with 0.38104. For 1 brass + 3 glass, the ranking reverses (0.63281 and 0.85990). A failure to find a reversal would have triggered a change to the face menu. This answered the local-order question; campaign viability still needed full runs. [Executable probe](tests/risk.mjs) · [Output](evidence/risk.txt)

**V1 — Full loop and recovery.** Build five orders, a finite shim economy, between-order refits, two endings, order-level inference and a versioned decision ledger. Drive Chromium through an entire campaign, restore during a pending roll, review every decision and reopen the persistent profile. The model example reaches the charter and the browser's simple first-action policy misses it. A one-order forecast initially concealed costs on later orders.

**V2 — Missing glyph in the navigation.** An independent screenshot reader observed an empty glyph after “Run ledger” in both desktop and phone views. The author reproduced it by opening the PNGs. Remove the redundant arrow text. Use the same native ledger button, recapture both sizes and check its accessible name through the browser. The batch coordinator retains the independent review. The same independent reviewer also examined socket handedness. With opposite pairs F1/F6, F2/F5 and F3/F4, the old F5 top showed F4 left and F6 right. Its signed determinant was −1, while the other five corner triplets had +1. Swapping those two visible sides fixes the reflected corner. A regression uses three fixed orthogonal axes and checks all six displayed views for perpendicular faces and determinant +1. The opening seed also changed to GILD-24, whose first pair offers two different materials and an immediate allocation decision.

**V3 — Reveal longer-lived costs before purchase.** Add a refit order book, with side-by-side chances for the current and proposed six faces on every remaining commission. A static-die assumption isolates the effect of the single purchase. On GILD-24 after the first order, replacing F2 glass with twin brass improves the next seal chance from 63.3% to 86.0% and cuts the following seal chance from 63.3% to 38.1%. The browser test checks both rows before fitting a different upgrade. This makes the cross-order cost visible without forecasting additional player purchases. [Refit screenshot](evidence/refit.png)

## Rules and verification method

The seed drives separate pseudorandom streams for the order schedule and socket indices. Each order pre-draws four pairs independently of prior orders. FNV-1a mixes the seed; a 32-bit Mulberry generator with rejection sampling selects indices. The browser never displays future socket draws. Source inspection can reveal them, so the game has no competitive anti-cheat claim.

For a target of (b, g) and n pairs left, enumerate the 36 equally likely ordered face pairs. For each pair choose the highest continuation probability among melting or giving a legal material from either face, then average across pairs. Deliveries subtract at most the remaining target. Already-complete targets have value one, exhausted incomplete targets zero. The forecast after a roll fixes the visible pair before optimizing the rest. The rules test checks 125 targets/builds against an independent enumeration, including duplicate and all-prism sockets. The independent enumeration maximizes over the first move before learning the second pair.

Every policy uses the same public-state allocation heuristic (completion probability, units delivered, then remaining imbalance). Each fit policy buys only if its allowed replacement improves the next order enough to change that probability. “Adaptive” chooses freely from the three types; fixed policies can choose the best socket but one replacement type only. The stock policy holds. The panel compares 256 shared seeds, not samples of players. The stock die cannot deliver five units in four pairs; ending with the original faces is a real strategic handicap. Prism-only builds can gain three earlier seals but cannot finish the five-unit orders. The set tests styles; it does not establish optimality. [Exact strategy implementations](tests/strategies.mjs) · [Panel output](evidence/strategies.csv)

## Author's visual inspection

Opened screenshots of the desktop bench, visible pair, touchscreen and refit states. The pair and material targets remained clear with reduced motion. On the narrow viewport, required materials and both allocation buttons precede the rack. The original broken arrow led to the V2 change. A duplicate face inventory on the original refit screen gave way to the V3 forecast. Browser checks exercised keyboard Enter/Escape, actual touchscreen taps, reload and malformed import without replacing the live campaign. Only Chromium was exercised. Colors, glyphs, instrument plans and bevelled die drawings use local canvas primitives and CSS.
