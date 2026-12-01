# Development record

## V0 · ring and terminal ownership

The risk probe isolates a four-stone bonus, a bonus suppressed by a sweep,
and a 15-seed lap. The first lap test caught the rival-store index wrong;
an explicit mapping fixed it. The three [raw results](evidence/v0.txt) are
reproducible with `python3 -B evidence/v0_ring.py`. V0 file SHA-256:
`177be7bc47e1770843b0d07c5dbb34679fc667ecee4b546cb282dd9867c3d7e5`.
The sketch leaves captures, a search player, and the interface for V1.

## V1 · a complete local game and study workflow

Rules now cover both seats, multiple laps, nonempty-opposite captures,
bonus turns and immediate sweeps. A depth-limited alpha-beta player, two
human seats, previews, hints, and a reversible portable journal connect
the rules to the terminal. Local two-player, computer play, rewind, redo
and saved replay were operated. The wide and linear recordings capture
real PTY input and echoed output. The 22-move file is an entire game.

Nine tests passed. The independent rule oracle distributes the quotient and
remainder of each sow over a mover-relative 13-slot vector, instead of
stepping seed by seed on an absolute board. It matched each move and capture
in 240 full seeded games. Unpruned minimax checked the pruned engine on
positions from both sides. Test and engine source checksums are in
[evidence/v1.sha256](evidence/v1.sha256); the checksum file itself is
`2b8c59104caa3690c366ff76d296f246bf01e25ee0c73c5f929fda8be5bc0cdb`.

Residual limitation: an eight-sow hint cannot guarantee optimal full-game
play. An exact endgame analyst could rank every legal move near the end by
its final store margin and expose an optimal continuation.

## V2 · protect existing files

Independent terminal review R1 found that `save` could replace an unrelated
notebook. A temporary notebook reproduced the loss in V1. Ordinary save now
creates a fully written file using an atomic, create-only hard link. A
separate `resave` command validates an existing regular replay before
replacing it. R2 found that ordinary move previews left the next player implicit. Preview now names the next mover and prints both final scores when a move ends the game. An entry-point regression covers the ordinary handoff. The save regression exercises an unrelated notebook, an existing
game and an intentional update. [Ten tests passed](evidence/v2-tests.txt).
V1 is preserved at batch commit
`5e0e0c935137173193092b64964a4f216f03f2e2`. [V2 source manifest](evidence/v2.sha256)
SHA-256 `e0d99e509d855d45850441e6d082ce4a019534b3acd0c667cecf9d866e32561f`.

All four V2 manifest files match commit
`677c95a162bae8c6c6d478bdfe12059bcd42d9fd`. The independent reviewer reran R1 on unrelated bytes, then updated
and loaded a valid three-sow replay. They confirmed R2's ordinary handoff.

## V3 · exact endgame analysis

A player can now compare the final scores for all legal choices in an
endgame, from an interactive prompt or a saved replay. The analyst
enumerates the full reachable tree with memoization and follows an
optimal reply at each position to produce a complete line. Depth is
unrestricted within a domain of at most eight live seeds. The upper bound
keeps interactive analysis predictable. A position from an actual 20-sow
opening distinguishes a four-point win, a two-point win and a four-point
loss for North. See [the report](evidence/endgame.txt) and
[operated session](evidence/endgame-terminal.txt).

Fifteen tests passed. The separate bulk-distribution rule oracle and
an independently written terminal minimax verified each candidate score
and every reply on the printed continuation. Coverage includes all
2,802 playable layouts with two to four live seeds when both possible
movers are counted, plus 48 deterministic five-to-eight-seed samples.
Bounds, ties, both CLI entry points and nonmutating study were checked.
[Full transcript](evidence/v3-tests.txt).
[V3 source manifest](evidence/v3.sha256) SHA-256
`76bf81051b6c87d36d7aa093e610ed981212f60be67cd370ff7802b699a9c868`.

Positions with more than eight live seeds use depth-limited hints. The
endgame analyst returns one optimal continuation per first move; tied
continuations beyond the first move are resolved by lowest pit number.

Final independent retest passed. The [examiner's report](../_lab/batches/20261201-c79237b0b4/reviews/P15-review.md)
records all 15 tests plus a separate implementation with no product imports.
Across 26 reachable endgames it checked 71 legal lines against 12,117
positions. Scores, optimal replies, ties, rankings and sweeps agreed.
