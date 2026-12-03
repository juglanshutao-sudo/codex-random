# 岩芯双簿 · Seam Archive

```sh
python -B archive.py play --solo --seed 17 --save my-survey.json
```

Play Amber against Blue. Try `lay D` to add the next two letters to wells D and E. On your next turn try `core E` if it still holds a specimen. The five stacks belong to both players. Turning a strip around can improve a contact for your rival as easily as it improves yours. The first survey takes about 10–14 turns.

- For two people at one terminal, omit `--solo`. Use `hint` for a suggested move, `save filename.json` for a portable record, or `quit` to leave.
- To continue on your own, run `python -B archive.py play --solo --resume my-survey.json --save my-survey.json`. The file includes the complete starting deal and every accepted move.
- For a completed example, run `python -B archive.py demo --seed 29`. Inspect the position after five turns with `python -B archive.py replay examples/field-29.json --turn 5`. Seeds 17, 29 and 61 have complete records under `examples/`.
- For paper play, print [the seed 17 sheet](evidence/field-17.svg) at A4, actual size. Make another with `python -B archive.py sheet field.svg --seed 29`. A full round fits on one side. Any SVG-capable browser can print the sheet.
- To audit a played paper round, use `python -B archive.py ledger examples/closing-29.json`. It identifies the exact numbered rows for each contact. To print the marked board, use `python -B archive.py sheet worked.svg --record examples/closing-29.json --filled`. Both commands accept `--turn N` to stop at an earlier turn.
- To try the critical decision, run `python -B archive.py play --resume examples/decision-29.json` and enter `hint`. The remaining strip can increase Amber’s guaranteed winning margin by two points.
- Run `python -B verify.py` for reproducible acceptance checks.

## Rules

**Set up.** Five public wells, A through E, each start with the letter on the field sheet. R is ruststone, S is shale and C is chalk. Everyone sees the eight two-letter strips in the order they will arrive. Each player has an archive, a public directional contact tariff and two drill permits. Amber acts first.

**Place a strip.** Name one of A–D as the left well. A normal lay adds the left letter to that well and the right letter to its immediate neighbour. A flip reverses those letters. Always add to the top. The two wells can have different heights. The next player receives the next public strip. On paper, write both letters on the row carrying the strip number. Read only the surviving letters in a well. Skip blank and crossed-out cells when finding consecutive contacts.

**Drill.** In place of laying a strip, spend one permit and take every layer from any one nonempty well. Write its well ID and letters in your archive, from oldest to youngest. Cross out the collected letters in that well on the paper sheet. Unused strips stay in place. A newly emptied well can start again from its next deposit. You may drill a single layer.

**Price the core.** Every specimen earns one point plus all its matching contacts. Examine each consecutive pair from oldest to youngest, counting overlapping contacts. Each player's three rates appear on the sheet. Other pairs earn zero. With Amber's seed 17 contract, `SCSCSS` has two SC contacts at +3, two CS contacts at +0 and one SS at +0. It earns 7 points. A mined core belongs to its collector for the rest of the game.

**Closing.** Immediately after the eighth lay, the other player takes one free core. The player who placed the final strip then takes one free core. Only a completely empty field allows a pass. Regular permits expire without compensation. Compare the archives' total points after both closing turns. Equal totals share the win.

## Development record

**V0 · contact-direction probe.** Before coding turns, test whether turning a strip over changes both contracts' incentives. `python -B probe.py` reproduces [the raw observations](evidence/v0.txt). Starting above R and S, laying RS creates RR and SS, each worth 1 to either collector. Reversing creates RS and SR, respectively worth 4 to opposite collectors. The six three-layer permutations produced sharply different prices as well. This established local choice, while leaving full-game tempo open.

**V1 · whole-game paper and terminal editions.** Added seeded public setup, permit accounting, both closing moves, contact scoring, a deterministic two-ply opposing surveyor, hot seat, record export, resume, turn-by-turn playback and sheet production. The original V1 opponent matches for seeds 17, 29 and 61 ended 11–8, 5–3 and 11–7. The short-horizon opponent values score, outstanding permits and the best available cores. Its play demonstrates the rules, while long-term sacrifice and tournament strength remain open questions.

**V2 · solve small finishes and settle paper adjacency.** Reproduced the reviewer’s ten-turn seed 29 position on frozen V1 `4d3fffbdfbd83016a69ea8d0c1f94649fe524d7a`. The old hint chose lay A, worth +4 against best play. The opponent and hint now use alpha–beta search to terminal scores whenever one strip remains or the upper bound on remaining turns is four. The bound counts unplayed strips, still-usable regular drills and closing turns. Earlier positions retain two-ply heuristic evaluation. The revised hint chooses lay D for +6. Flip A is equally good. `python -B endgame_check.py` enumerates an independent point-carrying game tree, including cases with all four regular permits still available. The printable board now explicitly says to skip blank and crossed-out cells when scoring contacts. [Raw counterexample and independent values](evidence/v2-endgame.txt)

**V3 · make a paper position auditable at any turn.** The blank V1 sheet showed where to write, while replay only showed compacted wells and final prices. The new filled sheet preserves every surviving and struck-through mark at its original strip row. Each strike identifies the collector and receipt, and the textual ledger gives the row pair and value for every contact, including zero-value pairs. Try the seed 29 closing branch. After lay D, Blue collects B and Amber collects C. Amber’s A3 specimen links S in row 4 to R in row 6 across the blank fifth row, adding 3 and bringing this core to 8. Blue’s B2 omits the previously extracted marks in B. The completed result is 13–7. This is a different branch from seed 29’s 5–3 whole-game demonstration. [Completed paper sheet](evidence/field-29-scored.svg) · [Raster preview](evidence/field-29-scored.png) · [Contact ledger](evidence/field-29-ledger.txt)

**Current demonstrations.** Rebuilt with the amended opponent, [seed 17](evidence/demo.txt) finishes 11–7, [seed 29](evidence/field-29.txt) finishes 5–3 and [seed 61](evidence/field-61.txt) finishes 11–7.

**Checks.** `python -B verify.py` plays 128 seeded random matches, checking every prefix against a separately coded pencil ledger and counting deposited materials. Ten ended level. It also drives solo, hot seat, invalid commands, partial saves, resume and final replay through the public CLI. The three supplied opponent matches all favoured Amber. Neither these matches nor random play measure balance among experienced people. Physical print quality and unaided human learnability await person-to-person trials.

## Form and design

Four possible presentations shaped the paper edition. A branching mine map would emphasize location while hiding vertical order. Removable tower tokens would expose height but obscure the interior contacts. A collecting album would foreground the finished specimens while scattering the common board. The chosen field log lines up all five wells on the same numbered deposit rows. Crossed-out marks keep the prior extraction readable, and letters plus contract names carry the same information in monochrome. Terminal rows are compacted after extraction but maintain exactly the same stratigraphic order. [Raster preview of the actual A4 sheet](evidence/field-17.png).

Two design problems drove the rules. First, both players needed to read the same stack differently. Opposing directed cycles make the orientation consequential. Second, paper players needed to remove a whole stack without destroying its history. Recording each strip on its own row and striking through excavated letters saves the initial field and every move.

## Three references

- **Santorini.** Roxley's turn comprises movement and adjacent building. Both players can see the changing heights. Seam Archive keeps the shared construction and replaces summit races with the interior succession of rock types. Its single-sheet pieces are cheaper to reproduce, while the physical height is less immediate. [Publisher rules](https://roxley.com/products/santorini)
- **Tak.** A carried stack distributes pieces on successive spaces, so internal order affects planning. The two neighbouring deposits in Seam Archive are a shorter spatial choice. Reading and pricing an excavated vertical sequence provides the longer horizon. Tak's road threats and tested competitive depth still exceed this edition's evidence. [Core rules](https://static1.squarespace.com/static/5e1ce8815cb76d3000d347f2/t/6a851fcb65cc630481b5dd85/1787109323888/TakCoreRules.pdf)
- **Jaipur.** The market asks players to judge collecting against cashing in before a rival. A shared core lets the rival cash in the very contacts you assembled. Jaipur's established multi-round pacing provides a benchmark for future human playtests. [Publisher overview](https://www.spacecowboys-games.com/game/jaipur/)

## Materials

Original abstract game, text, vector sheet and seeded synthetic deals. Field numbers identify game setups. No geological observations or third-party artwork are included. Program and verifier use the Python standard library, tested on CPython 3.12.14 (PSF License). Inkscape 1.4 (GPL-2.0-or-later) rasterized the bundled preview; it is optional for play. Rebuild the preview with `inkscape evidence/field-17.svg --export-filename=evidence/field-17.png --export-width=796`. The broad labels ruststone, shale and chalk serve as fictional game symbols.

[独立初审、修正记录与冻结版本复验](REVIEW.md)
