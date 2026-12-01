# Stage evidence

## V0 · stable rotation

**Hypothesis before test.** A fixed 6 × 6 coordinate system permits four directions of stable compaction without reversing token order. Reject if any of four hand-computed sparse boards or a two-turn placement/rotation trace differs by a single identifier. Budget: one pure engine, four directional fixtures, two moves. Duplicate colors carry distinct integer IDs so a color-only match cannot hide an inversion.

**Observed.** `node tests/spike.mjs` passed four directional arrays of 36 cells and the drop and tilt states of two moves. Downward lane 5 lands at index 34 and tilts to index 30. The next leftward lane 6 places token 2 at index 31; the up tilt puts 1 and 2 in top columns 1 and 2. The engine also records the winning phase. Still open at V0: browser operation, AI, completed match, replay and independent verification.
