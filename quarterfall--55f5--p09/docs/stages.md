# Stage evidence

## V0 · stable rotation

**Hypothesis before test.** A fixed 6 × 6 coordinate system permits four directions of stable compaction without reversing token order. Reject if any of four hand-computed sparse boards or a two-turn placement/rotation trace differs by a single identifier. Budget: one pure engine, four directional fixtures, two moves. Duplicate colors carry distinct integer IDs so a color-only match cannot hide an inversion.

**Observed.** `node tests/spike.mjs` passed four directional arrays of 36 cells and the drop and tilt states of two moves. Downward lane 5 lands at index 34 and tilts to index 30. The next leftward lane 6 places token 2 at index 31; the up tilt puts 1 and 2 in top columns 1 and 2. The engine also records the winning phase. Still open at V0: browser operation, AI, completed match, replay and independent verification.

## V1 · full match and persistent branching replay

Original V1 browser evidence comes from the 1440 × 900 human/Club match and the 390 × 844 touch local match. The first ended at turn 15 on a tilt with four winning cells. Reloading the archive, stepping backward and forward, and playing the final decision again from a branch reproduced the ending. On the phone nine touch moves led to leftward gravity with up next. Import and rewind succeeded without horizontal overflow. No JavaScript errors were recorded. See `tests/browser.py` and `evidence/operated.json`. The independent V1 report at batch review P09-visualqa additionally compared 4,046 positions in 320 games with an independent oracle, including 9 simultaneous-line draws. At this stage the numeric shortcuts failed from ordinary buttons and lane activation lost keyboard focus.

## V2 · independent review fixes

The new Chromium regression first failed at the reviewer's first action: with focus restored to New match, pressing 3 left the counter at TURN 01. The shortcut handler incorrectly excluded every ordinary button. It now excludes typing, modifiers, dialogs and repeated keystrokes, and accepts digits from ordinary controls. Keyboard-initiated moves remember the lane through both animation and the CPU response; when the next human can act the matching legal lane receives focus, or another legal lane if that one filled. At a terminal position focus moves to Review. The native dialog is named from its dynamic title.

The on-board header now names the entry edge before the board on mobile. Larger edge numbers have vector direction markers. The Review link uses a drawn arrow, avoiding the missing icon glyph observed on Linux. The mobile heading and New match remain on one line at 390px. `python tests/keyboard.py` reproduces both reported shortcut sequences, Enter focus continuity, dialog naming and protected typing. Chrome touch/desktop smoke, screenshots and independent retest are separate checks.
