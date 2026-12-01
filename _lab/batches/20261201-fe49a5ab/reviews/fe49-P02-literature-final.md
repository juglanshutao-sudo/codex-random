# P02 supplementary independent literature review

Reviewer /root/p07, CPython 3.12.14, 2026-12-01 UTC. Reopened commit 2e5dec9 in /tmp/fe49-p02-final-review via `git archive 2e5dec9 calibridge--fe49a5ab--p02`.

- `python -B decompose.py evidence/main > /tmp/fe49-p02-final-review/check.csv` and `cmp /tmp/fe49-p02-final-review/check.csv evidence/decomposition.csv` returned 0. On the original stable law, `components([0.5]*41, mass, truth)` returned exactly zero squared reliability error and lost resolution 0.029982153480071386. Identity returned squared reliability error 0.01332540154669839 and zero lost resolution. The revised title paragraph poses the question in terms of Brier loss and its decomposition now quantifies both explanations.
- `git log --oneline 2e5dec9 -- calibridge--fe49a5ab--p02/docs/confirmation.md` showed the separate seed plan 7d14979 followed by results d4d3bf3. The README explicitly identifies V1 design and result as simultaneous. `python -B calibridge.py run --seeds 64 --seed-start 4100 --out /tmp/fe49-p02-final-review/independent` reproduced the complete confirmation transcript byte-for-byte, stable −0.011476. The scoped Brier claim is supported on the additional seed block.

Both V1 issues raised in this review are closed. This supplementary check pertains to interpretation and provenance.
