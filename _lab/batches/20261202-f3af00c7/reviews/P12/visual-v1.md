# P12 independent visual and interaction review

2026-12-03 UTC · reviewer /root/visual · V1 candidate 594c6f65

## Blind inspection before viewing source or running the game

The desktop board gives every stone and empty cell its coordinate. Bright empty lettering and a six-row evaluation use the same names. The warm highlights on mobile distinguish the actual four-stone win and the intersecting three, including their shared C2, with a printed coordinate sequence. The title, puzzle goal and turn remain easy to locate at small width. The displayed move table reveals C4 on the desktop capture, so the default visibility and actual route from a learner’s first attempt to the forced line deserve testing.

## Frozen build and direct play

Reviewed 594c6f65786b804e5421762a9785faa948e01401 using `python /tmp/f3-freeze.py 594c6f65 P12`. I inspected engine.js, app.js, studies.js, HTML/CSS, the standalone certificate checker, the README and the brief. I ran `node tools/test.cjs`, `python /tmp/f3-visual-P12.py P12 <extracted-project>` and `python /tmp/f3-visual-extra.py P12 <extracted-project>`. A loopback server and independent Playwright/Chromium driver exercised the real 1280 × 900 and 320 × 720 pages.

- The initial move table was hidden. Opening the rules correctly identified four-before-three precedence, white's first move, the board variant and the original designers. I independently downloaded all four current-position certificates via the interface and reopened each with the project’s Python checker. It validated 127, 265, 450 and 12 edges. Scores/distances were win/3, win/6, draw/6 and win/1.
- Played the displayed optimal variations through actual cells: C4 E3 D3 (black four); D3 C4 C1 D1 B4 C2 (white traps itself on two axes and black wins); D2 B5 B4 C3 A3 D4 (draw); C2 (white wins with a simultaneous three and four). On all terminal boards no placement remained enabled. Back, forward and reload preserved the terminal outcome and coordinate witnesses.
- Space on C2 in the first study produced an immediate black self-trap with C2–D2–E2 shown. Changing a future variation after rewinding produced exactly C4 D3. Duplicate A3, out-of-board A2 and cursor 3 on a one-move record were rejected with the current position preserved. Imported `| A3 B3 @1`, stepped once and exported cursor 2. Free play opened with all 19 empty cells and explained the seven-cell analysis limit.
- The 320 px touch layout had no horizontal overflow. Tapping C2 in study 4 drew four winning and three losing markers with both coordinate sequences shown. No uncaught browser errors.

## Findings and repair criteria

1. **The game result does not evaluate the exercise goal.** Study 4 asks for the single move creating both a three and four. Playing D3 (four only: B3–C3–D3–E3) and C2 (four and three) produces the same white-win headline, “四连优先”, and the same disabled “本变化已终局” action. The stronger goal is never graded, including when the user legally wins with the wrong answer. On study 1 a plausible wrong B4 simply changes the turn; this is reasonable during exploration but the learner cannot request a first-move assessment or direct refutation. Add a study verdict or explicitly requested assessment with a line witness: D3 wins without the requested collision; C2 meets it. For the forcing studies, expose one verified best reply that refutes a plausible alternative, with coordinates from the existing tree. Keep free-play adjudication intact. This directly exercises the forcing-sequence idea in [Browne’s original Yavalath discussion](https://human-competitive.org/sites/default/files/browne-paper-3-yavalath-07.pdf).
2. **Four-only outcomes are labeled as precedence events.** D3 alone renders “四连优先”. Distinguish a plain four-in-a-row from an actual same-move four/three collision in the witness label. Existing coordinates are correct.
3. Keyboard activation works, but replacing all board buttons leaves `document.activeElement` at BODY after Enter on a nonterminal move and after Space on a terminal move. The next Tab tested on the nonterminal board moved to B4. Preserve an intentional board/replay focus target after redraw; test a whole variation using keyboard only.
4. The two close studies and the player-visible coordinates translated cleanly into the [Ludii-style replay semantics](https://ludii.games/details.php?keyword=Yavalath). A short principal-variation explanation at the learner's request would make the already complete downloadable tree intelligible without opening JSON.

**V1 disposition:** game adjudication, legality, four puzzle trees, replay, records and small-screen operation passed. Exercise-specific assessment and plain-four labeling need a frozen recheck before certifying the teaching workflow.
