# Iteration ledger

| Stage | Risk or workflow | Implementation and measurement |
|---|---|---|
| V0 | One die or one opening pick might always dominate. | Searched four six-face distributions and implemented an addressable seeded engine. The four directed win counts are 21, 24, 21, 21 out of 36. Run node tests/v0.cjs. |
| V1 | Can a player finish, lose, win and reconstruct a tour with real choices? | Implemented three opponent policies, a three-of-four ordered draft, two shared redraws, conditional odds, resume, JSON export/import and a 22-frame replay. Checked every ordered pairing via a separate Python CDF calculation, 48 redraw targets, 2,304 legal opponent lineups and 48 complete policy runs. Played the same seed to a win on desktop and a loss on touch, restoring a cast after reload and reimporting each downloaded scorecard. See evidence/browser.json and screenshots. |
