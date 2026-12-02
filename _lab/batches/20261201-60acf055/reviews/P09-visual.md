# P09 · Carbon Escrow · independent print review

## Blind image inspection

I opened all four supplied PNGs at their native resolution before reading the project files. The first deck page contains six landscape plates with paired storage and successful-forecast values. The three remaining cells are the register and the two named forecasts. The dotted 3 × 3 grid carries through the second sheet. The last sheet provides B’s remaining 4–6 cards above the drying rack and six-row ledger. Both bid decks use numerals and counts of marks. Their upright rectangular and slanted brush marks distinguish the players in monochrome. Each page has a 50 mm scale.

The Chinese field manual tells players to print single-sided at 100%, keep the bottom of the third sheet, use thick paper or opaque sleeves, put the two six-card hands apart, choose the initial register holder, shuffle the plates and reveal three. Numbered resolution steps and the example of two different transactions in one round explain the ownership of forecast payouts. A tie uses the current register holder, then transfers the register. The sixth-round storage instruction, tied-game rule, tally columns and total-score check are visible. The play objective passes on the artwork. The component labels and numerals are easier to read at a distance than the small payouts, action key and manual text. Those details call for table-distance reading at full size.

| Directly inspected image | SHA-256 |
| --- | --- |
| `deck-1.png` | `09de700742dde94689f1ec4b38bce17e19756304f4237a74ce4f943b29e3da5e` |
| `deck-2.png` | `4d761bde6a670753f0adcf5fec5ef0667e2c3546a0369a3f0315caeaccdcdaed` |
| `deck-3.png` | `0fa2bff876585416515e089725cf6f6f5e6d18886a29ba3bcb1dead8cee729f5` |
| `rules-1.png` | `49f6411db81abbf03ab67747b644fef33ee3b63c7aa2098cc435131127eecf20` |

## Blind runtime screenshots

Both the 1120-pixel desktop and 390-pixel mobile views keep the current plate and two previews in one row. In the displayed second round, A has already used 5, B has used 2, the current plate is 2, and the next two are 6 and 1. The bid-entry heading specifies that physical cards have already been revealed. The rack says A hung Mountain Pass and predicts B. The running scores, earlier bids and winner are visible directly below it on mobile and adjacent to the entry area on desktop. These facts are legible in both views. Neither static frame shows the selected-button state or the resolution controls after entry. Those need a live probe.

| Directly inspected image | SHA-256 |
| --- | --- |
| `table-desktop.png` | `f4a20a111c73a0d55ee5e944177c3348de7f0e2c069de7d8283540eb3e73de55` |
| `table-mobile.png` | `c8601150d2ae5efc3d632359e88db0114a0efd87f8c91eb843f678f5d93431e3` |

## V1 independent gameplay

Reviewer `/root/visual_review`. Frozen commit `1f5d8248e70297e3c320f0c12e4e1a0376a0c1ac`. The six snapshot image hashes match the blind images. The goals were independently resolving six rounds, including prior forecasts and the tie register, checking the two-card lookahead, preserving the ledger across refresh, and replaying saved decisions.

I chose the sequence 4–2–6–1–3–5 and A as the starting register holder. Before testing, I calculated this ledger from the print rules. I then entered both revealed bids through the real Chromium buttons at a 390-pixel viewport, including the final mandatory bank. The running balances matched after every round.

| Round | A/B bids | New plate action | Running A/B |
| --- | --- | --- | --- |
| 1 | 5/2 | A hangs 4 on B | 0/0 |
| 2 | 3/3 | A wins the tie and hangs 2 on B. B receives the failed 4. | 0/4 |
| 3 | 1/6 | B banks 6. A receives 4 for predicting B. | 4/10 |
| 4 | 4/4 | B wins the tie and hangs 1 on A. | 4/10 |
| 5 | 6/1 | A banks 3. B receives 2 for predicting A. | 7/12 |
| 6 | 2/5 | B banks 5. The final rack is empty. | 7/17 |

The total is 24, equal to 21 plus 2 and 1 for the two correct forecasts. Button states required both bids before revealing. The preview contracted from three plates to two to one as the deck ran out. Refresh after round two, export after six, undo to five, re-import the complete game, and replay with B holding the register all produced the expected public state. The supplied 5,832 prefix checks passed, and the three distributed logs replayed to 26/5, 15/6 and 10/16. PDF metadata reported 3+1 A4 pages measuring 594.96 × 841.92 pt.

```sh
cd /workspace/review60/V1-P09
python /tmp/review-60-visual-P09/table_probe.py "$PWD"
node src/check.cjs
node src/replay.cjs examples/*.json
pdfinfo print/deck.pdf
pdfinfo print/rules.pdf
sha256sum evidence/*.png
```

**Disposition** — accepted for these V1 print and digital gameplay criteria. The browser exercise used localhost because the managed Chromium policy blocks file URLs. This was a single reviewer's simulated two-player playthrough. Physical printing, cutting and unaided play by two human participants remain untested.

## Final V3 retest

**Accepted at `4fb869b37c1a29d6566601b8773b10cd458ef7ec`.** The six plates now have larger bold storage and forecast payouts. Four labeled steps on the third sheet make the resolution sequence easy to consult during play. The rules example distinguishes payment for the old plate from the decision about the new one. I opened all four print renders and reproduced their PNGs directly from the two issued PDFs with PyMuPDF at 1.35×, byte for byte. The PDFs still comprise 3+1 A4 pages. Deck and rules PDF SHA-256s are `11f198bb3a902ed26dd4b7b874147f1b4f34c801abc22a1aa3618307cfdd4185` and `826e9937bacaf57add8feb33b542e457f8b4bf0f59d152cb0d4d0f88a2cba4f6`.

I opened the desktop second-round decision, mobile fifth-round decision and live resolution screenshots. The A/B order is explicit, the actual action is marked, the alternative margins use the current winner’s perspective, and the mobile section retains all three choices. I replayed the V1 probe to 7/17 through round six, then reopened its saved game in a fresh mobile page. I selected each of the five eligible rounds and compared the displayed final scores and signed margin changes in all three columns with a separate calculation. All 15 pairs matched. Legal next-hand outcomes counted A/B as 12/13, 5/11, 5/4, 3/1 and 0/1 respectively. The supplied 5,832 prefix checks and 45 alternative checks also passed. This remains digital play by a single reviewer.

```sh
cd /workspace/review60/V3-P09
python -B /tmp/review-60-visual-P09/table_probe.py "$PWD"
python -B /tmp/review-60-visual-P09/review_final.py "$PWD"
node src/check.cjs
sha256sum evidence/{deck-*,rules-1,replay-*,table-resolution}.png print/{deck,rules}.pdf
```

| Final inspected PNG | SHA-256 |
| --- | --- |
| `deck-1.png` | `47e2b8d64058c51df74b87cfc1ef3170d014c73a38e6a6f4cc1a8dbea8cc6484` |
| `deck-2.png` | `4d761bde6a670753f0adcf5fec5ef0667e2c3546a0369a3f0315caeaccdcdaed` |
| `deck-3.png` | `7c9395a6d96c1b3c4030d58158192da63f3afa10e52564e982c5898ff77a76f9` |
| `rules-1.png` | `811b613860907811fb1c85fe024b6495ef4d8e48544887e5e5c67ee0bdbd60b8` |
| `table-resolution.png` | `40968e0e0c27ae8e3d05788d8df4aa161233eb35d9dd214fbff6259053d0fe07` |
| `replay-decision.png` | `481f0551bfe943d4214f96656edcaa660345eaea1c1e8b4e30f6c0b3d277cdd4` |
| `replay-mobile.png` | `3b4c21f5f7bd21edbd0df9a9cf444055d2a8e87bd3b4a8aadb6aa15c835482d9` |
