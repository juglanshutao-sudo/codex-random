# P03 final research review

**PASS · LIT-03 closed.** Independent reviewer `/root/review_literature`, 2026-12-03. V1 baseline `faabd524622a084894808943a13d246a1e8e0abc`. Final frozen tree `5b1e8d23844f4a801f2f0af7ba7e41426b1a03f2`. I selected the V1 reviewer’s adversarial law X. The project authors implemented and documented V3 independently.

I reran the exact rational recurrence in [my V1 review](literature.md). The mean is 6/5 for both laws, and both have positive zero-offspring probability. The first three single-founder cumulative risks are lower for X. At generation 4, X gives .5944527393939495, exceeding A's .579925764407296. Direct residual signs bracket the ultimate X risk between .74295920 and .74295921, while A has ultimate risk 2/3. These findings reproduce through the public interface.

The V3 rationale for permanence of the crossing is correct. The PGF difference times ten factors as (1−s)²(s²+3s−1), which is positive at every s between the lower crossing point (√13−3)/2 and 1. The A trajectory is already above this point at generation four and increases. Strict increase of the X PGF then preserves the ordering for all later generations. Equal positive founder counts preserve it under exponentiation. I independently checked the public output for seven founders through generation 120. As a file-level check I reran the authors' script on a private copy of the frozen tree; its 63-row CSV was byte-identical to the committed one.

```sh
python3 -B lineage.py compare examples/rank-reversal.json --founders 7 --generations 120 --format json
python3 -B reversal.py
cmp demo/reversal.csv /tmp/b906-frozen/5b1e8d23844f/lineage-horizon--b9067e--p03/demo/reversal.csv
```

The report identifies the endpoint as cumulative extinction, explains the post-review model search, and preserves the original six-law design and critical-tail threshold results. A constructed example supports the possibility of a persistent horizon-dependent rank reversal. Its frequency in a population of offspring laws and its demographic prevalence are outside this experiment. The source PGF composition and least-root treatment used in the original review are sufficient for the proof. [Singh, §§2.1–2.3](https://math.uchicago.edu/~may/REU2024/REUPapers/Singh.pdf)
