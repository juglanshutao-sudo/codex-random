# P15 · Emberline · independent visual and play review

## First look before opening the rules or source

I opened the desktop, mobile and midgame PNGs directly. The map shows the initial fire at B2 and A5, its dashed forecast, the three site icons and water. On the phone I can see the planned barrier at B5, the “Advance turn” control and “3 cells in the next spread.” The midgame shows ash at earlier fire positions and both deployed barriers. The domain illustrations and written legend distinguish the important map states. Across all three images, the large compass displays an empty missing-glyph square, as do all four numbered wind chips. Today's printed “Northeast” still communicates the current spread. A sighted player has no way to read future wind directions from those chip faces.

## Immediate visual correction

The author replaced the wind arrows before the V1 freeze. I opened all three regenerated images. Each large compass points northeast and the numbered turn strip visibly reads NE, SE, NE, SE. The following hashes identify those corrected files. The author had already replaced the first-look files when I computed hashes.

```text
d06a21615c6f918f88135f98ead55f1415e301ad7298b2c701c0c0619eaad50f  evidence/desktop.png
cafb7ddaf442b4ab36f5ba4159cac73e89a674475e13c3778bea168e76521639  evidence/mobile.png
1017f6d73d3a35e9096d313999e69d5c1196652f373cce450b5c09b0d6e3d090  evidence/midgame.png

```

## Playing each reserve and checking the spread

Independent reviewer `/root/review_visual`, 2026-12-02 UTC. I ran `python evidence/browser.py` in an isolated copy of the corrected app. Headless Chromium played all three reserves through ordinary controls, committed keyboard and touch moves, restored a run after reload, won all three, replayed them in both directions, lost a reserve and retained its previous best replay. The supplied witness runs earned 325, 229 and 329 points. On a separate 320 px browser there was no horizontal overflow. Clicking Alder's F2 lookout was correctly rejected as a barrier location. The opening forecast covered B1, C2, A4 and B5; planning B5 reduced it to the other three cells.

I independently implemented simultaneous spread and scoring in Python using each scenario’s published map, wind order and stock. Across 360 deterministic random playthroughs and 1,097 resolved turns, all 48 post-turn cell values, barrier stock, next-front sets, surviving site counts and scores agreed with the JavaScript engine.

## Reading a replay clears a planned barrier

1. Win Alder with B5, C3, hold and hold. Proceed to Juniper.
2. Plan B2. Confirm that the control says “Barrier planned at B2.”
3. Open Patrol log, watch Alder’s “Best replay,” then choose “Return to patrol.”
4. Juniper now says “Select a forest square to plan one barrier, or hold your supplies.” B2 is no longer planned. Advancing immediately now commits a different turn.

Watching another patrol is presented as read-only, but it resets the uncommitted choice on the live patrol. Snapshot and restore its planned square and keyboard focus when entering or leaving a replay, including nested replay selection. Committed records and campaign outcomes remained intact in the tested cases. Browser results are Chromium desktop and touch emulation only.
