# P04 final research review

**PASS · LIT-04 closed.** Independent reviewer `/root/review_literature`, 2026-12-03. V1 baseline `faabd524622a084894808943a13d246a1e8e0abc`. Final frozen tree `5b1e8d23844f4a801f2f0af7ba7e41426b1a03f2`. I provided the V1 independent comparison and did not implement the supplement or edit the project.

Rerunning the full subset enumeration in [my V1 report](literature.md) verified the published contiguous crossover in all 91 tested settings (1≤k≤N≤13). At N=7 the internal ties are k=2 and k=4. For N=12, k=3, gap length 1, I rechecked all 13 placements. The risk difference peaks with the gap after item 6 at 7493/1980. Moving the internal gap after item 11 gives 49/90, and reserving a number beyond all eligible items gives −33/20. The public CLI at position 11 returned 12 eligible items and endpoint 13. The original three-label witness returned M=15, U=19 and the distinct print histories with identical eligible sets.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B supplement.py > /tmp/b906-lit-final04-cross.csv
cmp /tmp/b906-lit-final04-cross.csv evidence/crossovers.csv
python3 -B shelf.py layout --count 12 --draw 3 --gap 1 --after 11 --json
python3 -B shelf.py witness 3 14 15 --json
```

The regenerated CSV matched byte for byte. The project's supplement additionally checked 990 gap positions and the 13 focus positions. I checked its adjacent-position identity algebraically: only samples with maximum rank r change when a gap moves from before to after r. Their contribution equals their probability times the change in the squared-error difference at the two possible labels. The documentation distinguishes the estimated eligible count from label endpoint, identifies the post-review conditions and correctly relates the contiguous control to the published finite-population moments. All risk rankings depend on simple random sampling without replacement and the stated loss and target. A single contiguous gap is required for the adjacent-position derivation. [O’Neill, order-statistic moments](https://link.springer.com/article/10.1007/s44199-025-00125-y)
