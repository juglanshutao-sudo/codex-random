# P02 final research review

**PASS · LIT-02 closed.** Independent reviewer `/root/review_literature`, 2026-12-03. V1 baseline `faabd524622a084894808943a13d246a1e8e0abc`. Final frozen tree `5b1e8d23844f4a801f2f0af7ba7e41426b1a03f2`. I supplied the V1 review case and did not author or edit the implementations.

The exact rational computation in [my V1 report](literature.md) reproduced all three positive-ρ cases. At N=16, q=1/2, α=.05, the exact/mid-p repeated rejection rates are .01960107/.03970257 for ρ=.5, .02534011/.05632809 for ρ=.95 and .02127075/.07681274 for ρ=1. The new CLI also returns zero for both rules at ρ=0. Its eight output rows for this supplement, including alternative q=.8, were byte-identical to the stored JSON Lines. The project's independent direct four-cell enumeration passed 240 configurations, including variation in the diagonal split. The original minimum fixed-margin counterexamples remain at N=7 for mid-p and N=8 for the exact rule.

```sh
python3 -B mcnemar.py mixture 16 --rho 0 1/2 19/20 1 --q 1/2 4/5 > /tmp/b906-lit-final02.jsonl
cmp /tmp/b906-lit-final02.jsonl demo/mixture.jsonl
PYTHONDONTWRITEBYTECODE=1 python3 -B verify_mixture.py
python3 -B mcnemar.py witness --max-n 8
```

I rechecked the source's type-I-error grid and odds-ratio definition. With a symmetric diagonal split, the proposed ρ=.95 has θ=1/361 and equal marginal probabilities. The journal grid uses θ=1,2,3,5,10 and N=10,15,…,100. The paper and V3 results are compatible. The text states how averaging the two fixed-D rules differs from constructing an exact unconditional decision rule and labels the extra study as post-review. Conclusions require independent identically distributed pairs with the indicated discordance probability. The high-α center convention remains explicitly reported. [Fagerland et al., evaluation of the tests and equations (3)–(6)](https://link.springer.com/article/10.1186/1471-2288-13-91)
