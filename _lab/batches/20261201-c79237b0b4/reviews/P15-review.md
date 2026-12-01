# P15 independent terminal and play review

Reviewer `/root/field_review`, implementation owner `/root/p15`. V1 SHA-256 values were `a33b0a773a3d752ecbecc8dea63ac00d35228ff87a3bbf1faf43894633561c13` for play.py, `1c05efa514a51ffbd1edcfb73e6af709e4ad1706e3b060bc5c2adf87ee9fa188` for journal.py, and `f93f53accef3f3262abc1dd0fc658e6dcdaf9aa5fa6119edb45f026dc9034906` for kalah.py.

Opened `python3 -B play.py` in a live pseudo-terminal before reading the visual rationale or README. North's descending labels, South's ascending labels, opposite sow arrows, and two stores let me read the first move and distinguish pit numbers from stone counts. I entered `help`, invalid `9`, `3`, `preview 1`, `1`, `undo`, `save /tmp/c792-p15-study.json`, `redo`, `history`, `quit`. Invalid input retained the state. South 3 left a seed in the store and earned a bonus. South 1 handed play to the computer. Undo took the journal back from move 3 to move 1 and redo restored both subsequent sows. The UI was inspected directly as terminal text.

Ran `python3 -B -m unittest -v` (nine passed) and `python3 -B play.py --replay evidence/match.json` (22 sows, South won 35–13, including the final capture and sweep). Changed the saved redo move after cursor 1 to pit 44. `python3 -B play.py --load BAD.json` rejected move 3 with exit 2.

- **R1, save clobbers unrelated data.** From a new session, `save FILE` silently replaced a pre-existing plain text field notebook containing `Prior field notebook` with an opening-game JSON. Requested a recoverable, explicit route for replacing previous game saves and preservation of unrelated contents.
- **R2, preview handoff.** The help says preview shows the next turn. After South 3, typing `preview 1` returned only “South 1 lands in South 5.” The unchanged board following it says South to sow. Requested an explicit next mover in the hypothetical result.
