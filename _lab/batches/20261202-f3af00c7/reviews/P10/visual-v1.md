# P10 independent visual and interaction review

2026-12-02–03 UTC · reviewer /root/visual · V1 candidate 9568d826

## Blind inspection before opening source or running the app

The desktop capture makes the star map the main object. Each pastel claim uses a letter as a second identifier, circular star labels sit at their exact rotation centers, and two red outlines locate the pair named in the reasoning panel. On mobile the 5 × 5 board and column letters fit, although the hint action and its explanation sit below the board. The selected A swatch has a second border, separate from the red hint. The board has occupied cells on first view, so the distinction between starting clues and a player's claim needs testing.

## Frozen build and direct play

Reviewed 9568d826ec0baf8404e0a97c6da06b2ff55998a8 via `python /tmp/f3-freeze.py 9568d826 P10`. I read engine.js, app.js, view.js, the four level definitions, paper.html, the README and the registered goals. I ran `node tools/verify.js` and `python /tmp/f3-visual-ui.py P10 <extracted-project>` using an isolated loopback server and Chromium. I operated the actual page at 1280 × 900 and tapped the 320 × 720 page. The independent UI driver lives outside the project.

- Completed and submitted all four boards in 5, 6, 11 and 10 paired steps. Every completed board and accepted result survived reload. Restart followed by undo recovered the exact solved cells. Selecting D, focusing A1, pressing Right then Enter claimed B1/B3. Erasing B1 removed both, and undo restored both.
- Filled 潮汐锁 through clicks with this rotationally symmetric but disconnected 25-cell assignment (row-major): DEEDC / DEEDC / FFDCC / BDACD / BDACD. Submission gave “星核 D 的领地被分隔”. The hint reported conflict. Restart recovered the playable puzzle.
- Incompletely filled boards were refused. At 320 px the fourth board’s hint and Apply worked, progress became 18/36, and document width was 320. No uncaught browser errors. The paper link on the fourth board produced 36 solved cells and eight cores on the blank sheet. A freshly printed PDF reopened as two A4 pages with text, 121 and 153 extracted characters respectively.
- The shipped enumeration produced 253 unsatisfiable, 7 unique and 1 multiple-solution example. Per-board counts with connectivity relaxed were 1, 4, 3, 2. The printed PDF and full browser exercise were separate from this supplied check.

## Findings and repair criteria

1. **Paper-checkable deductions fail on three levels.** On 潮汐锁 follow Hint/Apply until “A1 与 B5 必属星核 F”. Both D and E are excluded only with “无法补全为连通对称分区”. The same generic answer occurs on the next tidal hint, two libration hints and one occultation hint. Five hints contain six such exclusions. A solver can independently verify an out-of-bounds or occupied partner. This output gives no corresponding cells or steps for the non-local case. Show at least one checkable cut/witness for each impossible candidate or an expandable exhaustively checked branch proof terminating in a verifiable contradiction. Test these five actual positions.
2. **Apply can execute a hint whose explanation disappeared.** On 近日点, request the opening hint, then click A1 using the initial A tool. The message changes to “A1 绕 A 半转会飞出边界”, yet both red squares and Apply remain. Clicking Apply silently claims the unrelated B1/B3 pair for D. Clear the pending hint on an unrelated feedback message, or keep its explanation tied visibly to the exact Apply action.
3. Simon Tatham’s [Galaxies](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/js/galaxies.html) sets a useful expectation for undo/restart, and the current UI fulfilled both in these runs. For the paper-puzzle practice described by [Grandmaster Puzzles](https://www.gmpuzzles.com/blog/spiral-galaxies-rules-info/), place the disputed coordinate pair and the disconnected fragment on the same diagram, using the existing coordinates in printed and screen views.

**V1 disposition:** playable, printable and mechanically correct for these exercised boards. The registered paper-verifiable explanation requires repair and an independent frozen-build recheck.
