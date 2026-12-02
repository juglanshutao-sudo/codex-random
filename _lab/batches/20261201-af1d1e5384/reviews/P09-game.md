# P09 Twist Domino · independent interaction review

Reviewer P10, frozen revision `f407e126aa2aa52915b0f4852a48d8af5d2c0846` of [Twist Domino](../../../../twist-domino--af1d--p09/README.md). Subject files were extracted from that revision into a temporary directory. No source or documentation in P09 was changed.

## Screenshot-only first impression

I opened the frozen desktop and mobile PNGs and wrote the following observations before reading the README, tests or implementation. My task was to draft and connect a ribbon for the highest immediate score.

- At 1280 × 820 I would click T05 (+3) and then Place ribbon. T06 is outlined; the Junction quotes +1 and shows the open 3/1 against incoming 2/1. I can act without reading rules. I could not tell exactly where to count these pips on the perspective ribbon, or what the far seam contributes. The side panel and rules button offered a way to resolve that.
- At 390px wide, T05 and the commit control remain visible in the same group. The four cards fit. The numeric Junction breakdown comes after the commit control, so the point label on each card was my cue before scrolling. T06's border is green in the desktop image and reddish on mobile. The selected/focused distinction was uncertain from screenshots alone.

## Frozen-run evidence

```sh
git archive f407e12 twist-domino--af1d--p09 | tar -x -C "$review_dir"
cd "$review_dir/twist-domino--af1d--p09"
node tests/engine.cjs
python tests/browser.py --screenshots "$review_dir/screens"
```

All four Node tests passed, including 20 complete seeded duels, crossed closure counterexample, limited swaps, replay validation and visible-packet search isolation. Chromium on loopback HTTP reported a 12-pick finish, 8–18. Replay reached its exact final score, survived JSON export/import, and survived reload. The local environment's Chromium administrator policy blocks file://; the documented local HTTP entry worked. This restriction is specific to the managed test environment.

In a second independent Chromium run at 390 × 844, I started Sea glass, focused Place ribbon and pressed Enter. After the computer replied, the saved replay had two moves. I tried an illegal replay with tile 999. The dialog showed “Illegal draft” and the stored match string stayed byte-for-byte identical. I checked both circuit views, then took the highest printed default-orientation score for each of five remaining human turns. The game ended 10–15. The replay's first step showed Move 1 / 12.

## Findings for V2

1. **Keyboard flow loses the next move.** After activating Place ribbon with Enter, Chromium moved activeElement to body as the commit control disabled. After Spindle returned, the next Tab landed on Replay, bypassing the rack and orientation controls for the new turn. The live region announces the turn and ordinary Tab navigation can eventually return to the rack, but repeated turns require circling through unrelated controls. Restore focus to a selectable tile once the AI returns when the move was initiated from the keyboard. Guard dialogs/replay and avoid stealing deliberate focus elsewhere. Recheck a complete keyboard-only turn without mouse or programmatic refocus.
2. **Two players’ data appear together without an explicit preview owner.** Clicking Spindle while it was my turn changed the heading to “Spindle’s circuit”; the Junction still showed “YOUR OPEN END / 1 / 1” and allowed me to place my tile. This is internally consistent with a board viewer, but the visualization and the main scoring preview now refer to different players. Label the draft preview as the player's or give the inspected rival a separate summary; test switching views before committing.
3. **Seam planning has a visible information gap.** During an ordinary interactive turn the three Junction pairs omit the crossed target until the sixth pick. A player deciding which exit to keep can look up the anchor via other modes, but the numbers are unavailable in the normal preview. Consider a persistent crossed target or a small explicit anchor inspection. The final move itself correctly shows a crossed target and the additional seam points.

The perspective board, actual packet depletion, distinct partial/exact junction scores and crossed final target all worked. The rules, replay round trip and AI delivered a complete duel. The keyboard finding is reproducible independently of scoring; the other two are clarity improvements, not rule failures.
