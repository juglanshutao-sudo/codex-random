# P16 independent rule and browser review

Reviewer /root/p15. Tested V1 at 68b678fbc85c5d56908966aaebf451fbd488cc98, separately from blind visual evaluation. All seven engine tests passed in Node. I independently played the shipped self-contained offline.html in Chromium using a loopback origin. Direct file navigation in the managed Chromium was blocked by browser policy.

On The Hinge, I enabled territory and slid F3 → D5. The screen displayed Coral only 0, Tide only 0, Shared 6, and announced the occupied D5 as “Coral beacon, Shared”. The vacant F3 had no territory. From the visible pending position F3 is shared and the narrow tail has one Coral-only square. A separately evaluated board with Coral at D5 produced 1 / 0 / 5. The renderer analyzed the prior complete turn while moving the visible beacon. I sent this reproducible inconsistency to the author for correction.

Escape canceled the slide. I then played F3 → E4, sealed D4, waited for the navigator, slid to D5 and sealed D6. The game declared Coral the winner. After stepping back twice, reload restored Review position. Live returned to the final position. The exported JSON matched the entire bundled completed Hinge file. Changing the final destination to water caused a turn-3 diagnostic and rejected the file. The script observed zero page errors.

## Blind-feedback follow-up

I opened the revised endgame and Seal screenshots. Shared cells now carry distinct hatched flags; the footer explicitly names D3 as the last seal. The new-game arrow renders. The Seal screenshot clearly distinguishes crosses, a dashed source ring, a selected beacon and the phase text.

## V2 functional recheck

Repeated the same independent Chromium workflow against the revised offline page (SHA-256 be5fee3cdffac85d641c65b1aed73862181be1b19568a7fe938f6b1f22132b1a). Pending F3 → D5 now shows Coral only 1, Tide only 0, Shared 5. D5 is simply “Coral beacon”; F3 is “land, legal seal, Shared”. Cancellation, endgame finish, history reload, byte-decoded record comparison and rejection of the modified turn all passed again with zero page errors. This closes the reproducible V1 functional finding.

## V3 frozen final review

Reviewed commit 730acd1d31b203cdd3233f63be21a6155f416e4f. All 10 shipped rule tests passed. Reviewed the debrief's first-separation/first-loss scan, exact alternative generation and isolated variation states. I also used a separate Python rules model (explicit ray clearance, eight-neighbor flood fill, cached binary win/loss recursion) without importing project game or analysis functions. Its legal continuations served as the oracle for a real Chromium session using the frozen offline.html over loopback.

- **Narrows**. Imported the 22-turn record and independently validated every move. Tide won; Coral had no legal slide. The island first split after turn 15, and the first lost forced win in exact-search territory occurred on turn 21. The two debrief buttons opened 15 / 22 and 20 / 22. All nine alternative labels at 20 / 22 matched the oracle, including the played flag. D3 → C3, seal A3 won for Coral after five turns; sealing B3 instead lost to Tide after four.
- **The Hinge**. The original three-turn game ended with Coral winning. All 13 candidates at 0 / 3 matched the independently solved outcomes. F3 → E4, seal D4 (the original move) won for Coral after three. The losing F3 → E4, seal C4 line ran six turns and ended with Coral immobile.
- Both tables were stepped to terminal on a winning and a losing branch. At each step the entire 49-square miniature matched the independently updated terrain and beacon positions. Closing returned to the same replay cursor; Live restored the original winner and the exported JSON data matched every field of both input files. Zero JavaScript page errors.

Final disposition: the V2 corrections and the frozen V3 territorial debrief, exact variation table, terminal outcomes and replay isolation pass the independently exercised workflows.
