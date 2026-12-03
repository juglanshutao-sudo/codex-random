"""Shared geometry in artwork units; every 1 unit prints as 0.24 mm."""
WINDOW, HEIGHT, STEP = 800, 300, 760
CUES = [i * STEP for i in range(5)]
LENGTH = CUES[-1] + WINDOW
SCALE = 0.24
LEADER = 160
SHEET_STEP = 1040
OVERLAP = 40
MASK = "M421 167 Q446 164 458 154 Q469 161 488 162 L507 170 Q464 178 419 175Z"
# Shift one join 20 units so both copies of cue III have room for a full arrow.
SHEET_STARTS = [-LEADER, 880, 1900, 2960]
SHEET_ENDS = SHEET_STARTS[1:] + [LENGTH + LEADER]
