# P01 final research review

**PASS · LIT-01 closed.** Independent reviewer `/root/review_literature`, 2026-12-03. V1 review baseline `faabd524622a084894808943a13d246a1e8e0abc`. Final frozen tree `5b1e8d23844f4a801f2f0af7ba7e41426b1a03f2`. I authored the independent review probe and had no role in the project implementation or its revisions.

I reran the complete Python block in [my V1 report](literature.md) from the frozen P01 project. It reproduced the six-ban move, with r₂ increasing from 9 to 10 while feasible schedules decreased from 4 to 3. On the shared five-ban background the removed and added cells occur in 0 and 1 schedules respectively. The revised public CLI gives these counts, their overlap, and the gained and lost schedules. Its account handles moves whose two cells can occur together.

I ran the commands below from P01. My independent count of the number of forbidden cells on each permutation agreed with all entries of the CLI hit histogram for the two move boards, the bottleneck, the cycle and the block example. The five-person bottleneck has histogram (0,36,0,72,0,12). The minimum number of violations is one and 36 schedules attain it. The project’s move verifier additionally covered 9,264 directed moves, including 2,320 with shared usage, and detected its intentionally compensated coefficient fault.

```sh
python3 -B rook.py --json --move --hits examples/move-before.board examples/move-after.board
python3 -B rook.py --json --hits examples/bottleneck.board
python3 -B verify_moves.py
```

The derived hit polynomial follows the binomial expansion in NIST DLMF 26.15.7, and the move calculation follows directly from set differences. The revised explanation answers the brief's individual-move question and preserves the original density and fixed-margin census. Its statements about exhaustive coverage specify the order limits. The six-ban construction establishes existence, with no minimality claim. All findings concern labeled square one-to-one assignments with hard bans. [NIST DLMF §26.15](https://dlmf.nist.gov/26.15)
