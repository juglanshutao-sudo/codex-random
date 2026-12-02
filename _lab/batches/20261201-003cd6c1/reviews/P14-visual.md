# P14 · Marble Parish · independent visual and play review

## First look before opening the rules or source

I opened the three PNGs directly. The Gatehouse names the target C3 and gives a six-jump objective directly above the board. The diamond in the empty target hole is visibly distinct from the green marbles and the brown empty holes. On the phone the hinted C1 marble has a ring, and the landing at C3 has a dotted boundary. The text repeats those coordinates, which makes the hint usable without relying on color. On desktop, the five-plate campaign and jump ledger are alongside the board. The study dialog uses a concrete hypothetical target and explains why parity compatibility can still leave no route after exhaustive search. The small coordinate labels and texture are easiest to see enlarged.

| Examined image | SHA-256 |
| --- | --- |
| evidence/desktop.png | 04842ae98470f7984481fab731150a3acd518a22899ad81d6cabba3e8173277c |
| evidence/mobile.png | ffa5909c05e64fb1721e2eb1463fe713a9526b6b1c440e9e87238a9f3bf15731 |
| evidence/study.png | 4ebaa896cc12ed1a9261620f4610540eaa26f5c07457d2d6fda4adee99f63cee |

## Real play, endpoint analysis and paper plate

Independent reviewer `/root/review_visual`, 2026-12-02 UTC. In an isolated project copy I ran `node verify.mjs` and `python evidence/browser.py --output /tmp/r003-visual/peg-result`. Chromium 156.0.8078.79 completed the five games through visible hint and landing controls in 6, 8, 10, 12 and 14 jumps. Input included keyboard, phone touch, invalid landings, undo, a reload midgame, a malformed import and a successful custom completion. Campaign progress persisted at 5/5. The three screenshots regenerated with exactly the hashes above.

I wrote a separate breadth-first reachability check from each printed campaign layout, using horizontal and vertical triples of consecutive coordinates. The exhaustive reachable-state totals were 35, 91, 374, 1,152 and 8,741. These contain respectively 1, 2, 2, 1 and 2 reachable one-marble endpoints. I asked the engine about every hole in each opening. Its reachable endpoint sets agreed in all five cases. On the real UI Gatehouse B1 was excluded by an explicit parity witness, with zero searched positions. Cloister B4 passed parity and was ruled out after 1,152 searched positions.

The printable Gatehouse was one A4 page. It raster-matched the supplied PDF. I opened the fresh raster: seven dark marbles, a clear C3 diamond, five coordinate labels per axis, legible rules and six writing lines. The PDF worked in software. No physical print or non-Chromium run was performed.

## Two dead-end messages

Import the valid board `o#*`. Its opening is already immobile. The game says “No legal jumps remain. Undo a jump or restart this board.” Both suggested buttons are disabled. The study correctly explains the target’s parity obstruction. An opening-specific message directing the player to Study or Edit would allow them to act on this result. On a 320 px viewport the document reached 325 px wide in this state.

Import `oo.*` and move A1 to C1. One marble remains at C1 while the stated target is D1. The app gives the same generic “No legal jumps remain” message. Naming the actual and required endpoints would explain the failed finish. The valid campaign puzzles and the verifier reproduced successfully.
