# P03 independent evidence review · V1

2026-12-02 UTC · Reviewer A `/root/review_a` · independent review of problem, hypotheses, prior work and scope. Snapshot `7695ce8a74004e1910cb1d84980c95a15f490c79`. Files were read by listing the commit's project subtree and extracting each blob by object ID with `git cat-file blob`. Tests and new outputs ran in /tmp. This is a V1 review.

## Verdict

Pass for the three-point conjunctive hypothesis with the specified starting order. A reversed start is equivalent to swapping color names here. An actual reversal of the comparative conclusion occurs at every registered q with an alternate starting order, and gives substantially stronger boundary evidence.

## Evidence

Reviewed PREREGISTRATION.md, the forward-shuffle mechanism, baseline, V0 direction check and raw per-cut and per-seat tables. 17d77edd records the protocol and V0 before V1 dd7baee9. I ran `python -B deal_bias.py --out /tmp/f3-a-deal-v1` and `diff -qr /tmp/f3-a-deal-v1 examples/registered`; all files matched. Independently iterated cut sizes 0…12 and combinations of left-packet positions, dealt from real packet tops and accumulated exact Fraction weights. I formed the fair table using the product of binomial coefficients divided by C(12,6) and summed absolute errors over every feasible red-count triple. For RRRRRRBBBBBB, signed snake-minus-cyclic TV was −33225/1048576, −38807/473088, −33225/1048576. The finite q comparison, dealing order and projected joint random variable all agree with the protocol.

At q=1/16 in joint.csv the only state with positive excess mass over fair was (2,2,2) for both cyclic and snake, with identical excess 181643972669/330712481792. TV sums all positive excesses, giving the reported tie without requiring equal joint distributions. Conger and Howald consider how deal order affects distance from uniform and give asymptotic analyses. Conger and Viswanath consider repeated colors and starting-order dependence. The authors appropriately bound Bayer and Diaconis's classical fair-cut model to the underlying mechanism. [Bayer and Diaconis](https://www.stat.berkeley.edu/~aldous/157/Papers/bayer_diaconis.pdf) · [Conger and Howald](https://doi.org/10.4169/000298910X515758) · [Conger and Viswanath](https://arxiv.org/abs/math/0503233)

## Requested evidence improvement

Run `python -B deal_bias.py --deck RBRBRBRBRBRB --q 1/4 1/2 3/4 --no-reverse --out /tmp/f3-a-deal-alt`. The exact differences are +4718459/20185088, +1115/7392, +4718459/20185088, reproduced by the independent combinations calculation. All three reverse the policy ranking at unchanged color multiplicities, deck size, q, dealing templates and metric. Add the locked-deck qualification next to these exploratory counterexamples and retain the original positive verdict. Explain a nonendpoint tie using positive excess mass, without treating TV equality as distribution equality.
