# P16 independent final review

Reviewer `/root/p07`, returning to my V1 proof-efficiency finding. Frozen release `f39157b5` in `/tmp/final-review/P16`. Linux x86_64, CPython 3.12.14, 2026-12-02 UTC. SHA-256 of stock.py is `5a6ba56f842e4c911a417750fc73439fac4e3242cb0fd87d4b2f671e67ebc913`; certificate.py is `c7fd5aa6c0f40c58e140d7c9e95dc6bc6ccd74c5112023d19e4bc3d594a77607`.

## Reproduction

In the frozen directory with `PYTHONDONTWRITEBYTECODE=1`, ran:

```sh
python3 -m unittest -q test_stock
sha256sum -c evidence/v3.sha256
for v in 1 2 3; do python3 studies/benchmarks.py "$v" > "/tmp/p07/p16-v$v-work.json" && cmp "/tmp/p07/p16-v$v-work.json" "evidence/v$v/work.json"; done
python3 ledger.py plan examples/window-frame.json > /tmp/p07/p16-final-frame.json
cmp /tmp/p07/p16-final-frame.json evidence/frame-plan.json
python3 ledger.py sheet examples/window-frame.json /tmp/p07/p16-final-frame.json > /tmp/p07/p16-final-sheet.txt
cmp /tmp/p07/p16-final-sheet.txt evidence/frame-sheet.txt
```

14 tests and every final manifest entry passed. All three seven-order benchmark exports reproduced byte-for-byte. The current frame certificate and bench sheet matched the archived output, including the 3593 material balance and 71 search visits.

## Prior finding and proof semantics

On the actual V1 review inputs I ran `python3 ledger.py plan /tmp/p07/p16-sym.json --budget N` and `python3 ledger.py plan /tmp/p07/p16-trap.json --budget N`, saved JSON, then ran `python3 ledger.py verify JOB PLAN`. Every verification returned 0.

* Twenty length-100 boards, ten identical 48-tick parts, 3-tick kerf. Budget 0 gave feasible, work 0, objective (1000,10). Budgets 1 and 100000 both gave optimal, work 1, same objective. This matches my independent single-slot lower bound. V1 had exhausted all 100000 visits. Work counts exclude preprocessing, as documented.
* Three length-10 boards, six parts 6,5,3,2,2,2, kerf 0. Budgets 0 and 1 gave feasible (30,3). Budget 100000 proved (20,2) in 65 visits. Two exactly filled boards provide an independent witness and matching length lower bound.
* Shipped end-match job, budgets 0 and 100000, returned feasible then optimal. Short-stock job returned unknown then infeasible. Both completed proofs took one visit; all four certificates replayed.

## Independent mixed-stock comparison

Built four five-board jobs with kerf 2 and lengths/left trim/right trim (17,2,0), (17,0,2), (L,0,0), (20,0,3), (25,2,2). Demand lengths are 7,7,5,3,3. Only L varied. Ran `python3 ledger.py plan /tmp/p07/p16-mix-I.json --budget 100000` for I=0..3 and verified each result. Independently enumerated 5^5 labeled piece-to-board assignments per job. For each occupied board checked g=usable−sum(piece lengths)−2·(piece count−1), accepted g=0 or g≥2, and minimized the pair (raw drawn, boards). No production functions were used in this oracle.

| L | Oracle and released planner | Work |
|---|---|---:|
| 16 | (33,2) | 65 |
| 17 | (37,2) | 201 |
| 18 | (35,2) | 136 |
| 19 | (36,2) | 140 |

The one-tick change from 16 to 17 raises the best objective. The result follows from the full-width final separation model and was independently confirmed.

## Certificate compatibility

Ran `python3 ledger.py verify examples/window-frame.json CERT` for CERT equal to evidence/v1/frame-plan.json, evidence/v2/frame-plan.json and evidence/frame-plan.json. All three status and objective claims replayed. The final verifier also accepted my own earlier V1 symmetric 100000-work feasible certificate and mixed trap 100-work feasible certificate. It reproduced their historical search statuses alongside the new, improved solver. On copies of the V3 frame certificate, relabeling its format as V1, adjusting work by one or changing optimal to feasible all returned exit 2, zero stdout and a replay disagreement. Adjusting a cut coordinate returned the kerf error, unknown format 4 was rejected, and replay limit 1 was enforced.

**Decision:** accept this release for its stated finite-stock model. The original proof-efficiency limitation is resolved on the reported fixture. General mixed-size search may still be exponential; the reported work comparison measures deterministic visits and the benchmark evidence does not establish field throughput.
