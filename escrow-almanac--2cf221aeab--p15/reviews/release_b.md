# P15 independent ordinary release review

Reviewed by release_b from a private git archive of bab0dd95c8352c6e79703f3f67947645b3d53fc8.

Verdict: **ACCEPT**.

I read DESIGN, README, setup, settlement, binding/replay and endgame code. The comparison to Goofspiel, boardgame.io phases and PGN explains what this game borrows at the workflow level. ./verify.sh passed, including the shipped game and paper-order workflow.

I ran separate complete CLI solo and mail games from seed 123 with separately reopened files each round. A separate rules implementation reproduced points, balances, tie power and final outcomes after each settlement. Solo yielded [2,24], wallets [6,0], winner B; mail yielded [11,11], wallets [6,4], draw. Mail went through both salted commitments; premature and reused openings were rejected without changing the public file. Replaying an inflated bid was rejected. For both seats on the last two lots of both games, an independent recursive bid-matrix oracle matched every reported guarantee and its first worst counterbid.

No real participants or external communications were needed. The stated single-coordinator and unsigned-file limitations remain relevant.
