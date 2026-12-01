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
