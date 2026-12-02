# Independent game and art review

Project 20261202-c7a91-P09, reviewer task /root/review_games. V1 commit cebbc717aa8a75b3915613d213747e34c371a981. All 24 project blobs were compared with Git object IDs and the verified files were served from a separate directory. The reviewer made no implementation changes.

## Blind visual read

I read evidence/desktop.png, mobile.png, composer.png and witness.png before inspecting the implementation. The incoming lead is Flare 6. Flare 1 and Flare 8 are the two legal choices and Flare 8 meets the first win requirement. The ticket asks for a loss next and leaves three results open. The composer shows target WLWLL, two retained clues and a minimum of two. Removing clue 01 yields LLWLL with all five plays visible. The coastal illustration, card suits and ticket hierarchy work on the supplied desktop and mobile captures. The current requirement stays visible above the mobile hand although the ticket follows it.

## Functional evidence

- Commands from a Git-verified snapshot: `node tests/v0.mjs` and `python /tmp/c7-games-review/p09.py /tmp/c7-games-review/p09v1`. Chromium 156.0.8078.79 ran via Playwright against a fresh ephemeral loopback HTTP origin. Source files inspected include src/solver.mjs, state.mjs, app.mjs, deals.mjs, style.css and index.html. The independently driven run used 1280 × 820 and 320 × 660 CSS-pixel viewports.
- Enumeration found 8/12/36 legal full hands and 6/5/15 distinct sequences at North Head/Low Sound/Cape Farrow. The suite compared 192/320/1,920 target/mask cases to its independent permutation implementation. This measures winner sequences, consistent with the registered composing goal.
- At North Head, key 5 could not play an off-suit card and the guide intercepted number keys. The hand F1 T9 T2 R8 F8 missed. F8 T2, reload, T9 R8 F1 met the contract. Undo and restart returned legal choices. Keeping 01/02 filed the two-clue minimum. Replaying all five steps after removing 01 gave LLWLL via F1 T2 T9 F8 R8. Removing 02 gave WWLLL via F8 T9 T2 F1 R8. Removing everything admitted six sequences and disabled filing. A custom hand produced LWLLW and reverting to the station preserved the filed best. An invalid saved route, mask and record recovered to two legal initial choices. A seven-card station accepted touch input at 320px with no horizontal overflow.
- The Crew’s follow-suit and visible tasks and For Northwood!’s exact outcome planning provide relevant comparisons. Here the three fixed deals and distinct per-trick spectra make clue removal and minimality directly verifiable. There is no comparison with hidden-information players or a study of human difficulty. The visual check covers Chromium and the supplied captures, not physical devices or screen-reader speech.

## V1 findings and required retest

1. **Kept position numbers are invisible.** With any kept clue in Compose, computed text and background are both rgb(23,76,76), contrast 1:1. In evidence/composer.png the position numbers disappear precisely on the clues used by the proof controls. This is consequential for mapping “Remove 01” to its clue. Set the kept number to a contrasting foreground in style.css, preserve the open-state style and retest computed contrast ≥4.5:1 plus desktop/mobile pixels on retained clues.
2. **Field guide ornament renders as an empty square** on both first-view captures. Its text action still works. Replace the font-dependent arrow in index.html with a reliable vector or remove the ornament, then inspect both first-view sizes.
3. The private loopback Chromium run recorded zero uncaught page errors and one missing-resource console entry. The independent server logged HTTP 404 for /favicon.ico; index.html has no icon declaration. An explicit local icon and a repeat network check would give a clean first load.

V1 finding 1 requires correction before visual acceptance. Retest against the named V2 commit.
