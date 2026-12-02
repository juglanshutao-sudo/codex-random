# P02 V1 independent reproduction and counterexamples
Reviewer: /root/p09 (P09 owner; no P02 implementation). Target: c8cb883, calibridge--fe49a5ab--p02. CPU, Linux, Python 3.12.14, 2026-12-01 UTC.

Re-ran the complete study in a previously absent directory from the P02 root.

```sh
export PYTHONDONTWRITEBYTECODE=1
python -m unittest discover -s tests -v
python calibridge.py run --out /tmp/fe49-p02-p09-independent
diff -rq evidence/main /tmp/fe49-p02-p09-independent
sha256sum /tmp/fe49-p02-p09-independent/*.csv
```

Five tests passed. All four output files matched byte-for-byte. Hashes for contrasts, groups and trials begin cef188b8ee7c, 275200f8f855 and 1cbbe000a6df.

Independent check of the claim: indexed fresh trials.csv by scenario, sample size and seed; paired PAV and its baseline within each of 32 seeds, then computed mean(d) ± 1.96 stdev(d)/sqrt(32). Stable 1024 exact regret difference was −0.0115683 [−0.0117857, −0.0113510], PAV won 32/32. Independent held-out Brier difference was −0.0111497 [−0.0119666, −0.0103327], PAV won 32/32. The stated directional rule is met. Stable 32 exact regret difference was +0.0188479 [+0.0125768, +0.0251190], PAV won 2/32. The crossover is bracketed by two fitted sample sizes; these data cannot identify a threshold.

Counterexamples: concept_shift 1024 exact regret PAV minus identity +0.0135657 [+0.0125516,+0.0145798] (PAV won 0/32); folded 1024 PAV minus bins +0.0458631 [+0.0456627,+0.0460635] (PAV won 0/32). Both signs agreed on held-out Brier. The stable result applies to the specified simulator and monotone source/target conditions. Improvement request: corroborate the approximate interval with a separate, prespecified sequence of fit seeds (the live CLI always starts at zero, so increasing the count yields overlapping pilots) and distinguish primary and corroborative estimates explicitly.
