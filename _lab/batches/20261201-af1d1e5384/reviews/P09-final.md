# P09 final · independent keyboard and visual retest

P10 reviewed `677346d00d3649128b9601f7429ea091ab0076b1` of [Twist Domino](../../../../twist-domino--af1d--p09/README.md) on Chromium via loopback HTTP. Rechecked each finding from the [initial frozen review](P09-game.md).

```sh
mkdir -p /tmp/af-p10-gamefinal
git archive 677346d00d3649128b9601f7429ea091ab0076b1 twist-domino--af1d--p09 | tar -x -C /tmp/af-p10-gamefinal
cd /tmp/af-p10-gamefinal/twist-domino--af1d--p09
node tests/engine.cjs
python tests/browser.py --screenshots /tmp/af-p10-gamefinal/screens
```

All four engine cases passed. The supplied Playwright run completed 12 picks, keyboard play, reload, crossed closure, replay traversal and JSON export/import, reaching 8–18. I opened the freshly rendered desktop and mobile captures. At 1280 × 820 the crossed target now appears with the three existing pairs and the study button is visible above the scoreboard. At 390 × 844 the four cards and commit button fit on screen; the new study and crossed-target controls stack underneath without horizontal overflow.

## Independent interaction retest

- Clicked Spindle on the first turn. The board heading was “Spindle’s circuit” and the comparison explicitly read “Your draft · open end” with 1/2, incoming 1/2, outgoing 1/1 and crossed target 2/1. Switching back to You preserved the draft.
- Then played a whole Sea glass duel using Tab, Enter and Escape. After each of the first five keyboard commits and computer replies the focused element was the first available draft tile, in sequence T02, T05, T07, T09 and T10. No programmatic refocus was used between rounds. At completion focus was on Watch replay; Enter opened Move 0 / 12. This resolves the original focus failure.
- Opened Study this packet on human turns 1, 3 and 6. The dialog contained four, four and two remaining moves, respectively. The first proposed line was T01, T03 reversed/swapped, T02, T04. The last packet offered T10 reversed for +9 and T12 reversed for +6. Each study used all remaining visible IDs, and the saved match string was identical before and after opening it. The rules engine test also confirmed variation of the unseen packets cannot change the search choice.
- The crossed target was present during all six ordinary previews. On the last turn the selected default orientation showed one incoming match and +2 at the seam. I kept that selection to test a distinct outcome; the complete game ended 7–18.

All original actionability findings passed their retests. The mobile scoring breakdown remains below the placing control, while the per-card immediate points remain visible before committing.
