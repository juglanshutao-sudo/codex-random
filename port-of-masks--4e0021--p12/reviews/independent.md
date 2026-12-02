# Independent experience and workflow review

Reviewer /root/research_systems · 2026-12-02 UTC · immutable commit `4e1b4c0114db9dfad25bf68ac63281ba4a6db324` extracted to `/tmp/steel-p12-4e1b`. I did not design or implement Port of Masks.

## Blind first impression

My only initial brief was “pass one device between three people to make a masked procession and reveal the print.” Before reading the README, implementation or tests, I opened the actual `desktop.png`, `small.png`, `handoff.png` and `small-procession.png` files and recorded observations in `/tmp/steel-p12-4e1b/blind-before-reading.md`.

The work surface and “Seal & pass” identify the main action. The closed sheet covers the drawing and explicitly asks for the next artist. The small screen puts the drawing before its explanatory text and controls, so changing the ink can require a trip down the page and back. The word “Narrow” and the tiny red seam ticks alone offered little indication of what the next artist receives. The gallery showed three complete characters and a clear export action, but its relationship to the newly created character was unclear from the images alone.

## Executed checks

On Linux with Chromium 156.0.8078.79 and Python 3.12.14, I ran `node tests/probe.cjs`, `node tests/model.cjs` and `python -B tests/browser.py` against the archived source. The browser suite needed a loopback socket. Desktop and touch-viewport flows, private geometry hiding, undo, file rejection, export, reload and Inkscape rasterization passed. The independent renderer produced a 420 × 594 sheet with 1,605 colors.

I also wrote and ran `python -u -B review_ui.py` in the extraction against a fresh loopback server. With separate clean Chromium profiles at widths 1,280 and 320, I tabbed to the block selector and chose blank paper three times. On each fold I canceled one keyboard stroke with Escape and made one with Space and Shift+arrows. Tab and Enter sealed, handed off and reopened each fold. After sealing, the drawing area was absent and keyboard focus landed on the handoff button; opening advanced focus to the drawing surface or final title. Both downloads yielded a 297 mm-tall SVG and JSON with one saved mark per fold. The fresh desktop screenshot reproduced the supplied composition. Visual inspection of the new 320px screenshot showed the header and ink controls wrapping cleanly. Document widths matched the viewport at both sizes. At 320px the seal button was below the initial 800px viewport.

## Reproduced loss of the edition title

At the reveal, enter “Salt Ribbon” in the focused name field. Reload **without** pressing Tab or clicking another element. On both widths the field displayed the entered title, while the SVG title still read “Harbour visitor.” After reload the input reverted to “Harbour visitor.” Entering the same title and pressing Tab updated both the later downloads and the reopened edition. The existing suite only tests the latter. A contributor can lose the last named edit even though strokes and handoffs survive the same reload action. Persist a valid typed name during input or before page unload. Preserve intermediate typing and composition behavior, and add a before-blur restore exercise.

**Disposition.** The three-fold game, hidden handoffs, keyboard path and printable artifact behaved as described; title persistence needs a targeted fix and fresh retest. Blind observations about seam visibility and mobile scroll distance are usability notes. Testing used automation and visual inspection; no physical printing, assistive-technology user study or three-person workshop was conducted.
