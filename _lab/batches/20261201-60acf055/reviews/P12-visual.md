# P12 · 灯芯账 · independent print and solo-play review

Reviewer task `/root/visual_review`. I opened the four named images before consulting the project brief, code or design narrative. The target was a player able to learn, complete and audit six nights with the printed ledger, dice and pencil.

## Blind image inspection

The ferry ledger gives the opening position (burn 0, wax 2), lease threshold of 15, all six commission windows, wax costs and payments. Numerical ranges sit beside a timeline. Each night has room for both rolled dice, its selected burn die, cumulative position, stock after deposit, order, cost, known loss, actual loss and carry. The sign-off boxes can be filled with a night number. The instruction sheet resolves the inclusive endpoints, waiting, use of the other die for wax, one order per night and application of evaporation after fulfillment. It says that every outstanding commission, including one whose window never opened, costs two coins. That specification makes later auditing possible.

I traced the separate archive sheet from the printed blue entries. On night 2, 9 wax minus B's 7 and loss 2 gives zero. Night 4 carries 3 wax after C and the loss. Night 5 waits, accumulating 8. Night 6 can thus pay 8 for E and end with 2 after the loss. The payments 10 + 6 + 12 = 28 and three undelivered orders leave a net 22. The explanatory sheet gives the reason for the night-5 wait and identifies the alternative of delivering D. No ambiguity encountered in this path. The order, original dice and each stock calculation remain legible in the filled sheet. This was a digital read of the supplied images.

| Directly inspected image | SHA-256 |
| --- | --- |
| `ledger-ferry.png` | `b59b6a3db136193053693a81e1bd7c2f68e275bfbadcd641eead1136a5420e4f` |
| `rules.png` | `555f2ceab6208ca6e5f750daa23a695fb78353ab52396167266599ee9ec35bcd` |
| `worked-example.png` | `0cfe30aef9183afdf6524d1bfa1a39e4a92ac0a3e5a355430d42a463a995eafc` |
| `closed-archive.png` | `cf0958cbb290791a78bec3e67599cbcf8d10103ba2abb1df8aa55fe3950e26f2` |

## V1 independent solo game

Frozen commit `7e46a8dd1aee234836b0ef85dd43c8fe9280b8ae`. I transcribed the six ferry commissions from the blind image into a separate calculator. I ran the actual `play` CLI interactively on a fresh seed (9347), making each move from the currently revealed dice and public ledger. My policy took the highest immediate payment and preserved wax when payments tied. An invalid first input was refused and the same night remained available. I compared the program’s running figures to the independent calculator at every step.

| Night | Roll | Burn / sale | Position | After deposit | Cost / melt | Closing wax |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 4, 3 | 3 / A | 3 | 6 | 4 / 1 | 1 |
| 2 | 6, 1 | 1 / B | 4 | 7 | 3 / 1 | 3 |
| 3 | 2, 3 | 2 / wait | 6 | 6 | 0 / 1 | 5 |
| 4 | 3, 2 | 2 / C | 8 | 8 | 6 / 1 | 1 |
| 5 | 1, 6 | 1 / wait | 9 | 7 | 0 / 1 | 6 |
| 6 | 1, 4 | 4 / D | 13 | 7 | 4 / 1 | 2 |

The receipts of 23 less two outstanding orders at 2 each give net 19, above the lease target of 15. The saved game replayed to the same figures. A separate exhaustive enumeration of all 3,288 legal paths through these rolls found the same ceiling of 19 as the project’s hindsight calculation. A second six-night ledger using all double ones and waits ended at −12, including payment for orders whose windows never opened. All five supplied tests passed. The print preflight found A4 geometry, in-margin text and embedded CJK fonts on all eight distributed PDF pages. The hashes of all four snapshot images matched the blind packet.

```sh
cd /workspace/review60/V1-P12
python -B /tmp/review-60-visual-P12/ledger_probe.py "$PWD"
python -B -m unittest -v
python -B branches.py
python -B check_print.py
sha256sum evidence/ledger-ferry.png evidence/rules.png evidence/worked-example.png evidence/closed-archive.png
```

**Disposition** — accepted for the six-night printed ledger and digital replay objective. I checked the print images on screen and simulated the physical bookkeeping by transcribing the values. This exercise used software-generated dice and did not include physical printing or a new human player.

## Final V3 retest

**Accepted at `a131e4f9ceb45e49fde1188c7f0f93e050e7cd31`.** The new illustrated lesson gives the workshop state and distinguishes night five’s revealed 4/1 from the 36 possible ordered rolls on night six. Its 6 × 6 grid isolates the upper-left nine low rolls. The side explanations link those outcomes to the four-wax requirement. The two bottom answers identify distinct aims, earning more on average or ensuring renewal. The final rulebook PDF SHA-256 is `5995b230b788365a50c395ab131acf9fe00559932d608fac5b48fa96de3503b3`. I re-rendered all three rulebook pages at 1.65× and obtained byte-identical evidence PNGs. The new lesson image SHA-256 is `5ca5e633c522b2294fe79e3141aa6bc64c61be7d52b3e1da3464eb172cb65e2b`.

I independently computed the available final deliveries for both assignments of every roll. All 36 cells extracted from the actual rulebook agree. Selling C yields 9 coins in nine cases and 22 in 27, for mean 18.75 and a 75% renewal rate. Waiting yields 15 in every case. The CLI recommendations agree for each objective. A replay containing only five rolls and four previous choices produced identical results to the complete record. I entered the complete recorded dice and decisions through `--table`, including a mistyped opening die and both live help queries. The final score was 15 and the saved dice and choices reproduced the input record. I also repeated V1’s different seed game, all-waits loss and 3,288-path enumeration. The eight tests and all nine A4 PDF preflight pages passed. Physical dice and paper remain untested.

```sh
cd /workspace/review60/V3-P12
python -B /tmp/review-60-visual-P12/ledger_probe.py "$PWD"
python -B /tmp/review-60-visual-P12/odds_final.py "$PWD"
python -B -m unittest -v
python -B check_print.py
sha256sum print/rulebook.pdf evidence/odds-lesson.png
```
