# Stage log

## V0 · Can one changed report create a false welfare improvement?

The hand calculation predicts the exact IA block, profitable swap and different DA outcome on three students and two seats. An independent Cartesian enumeration yielded the single stable seating. The CLI fixture subsequently reproduced all assignments and Bao's original rank improvement from 3 to 2, while switching their top two under DA left them at rank 2. Reproduce with `python seatforge.py examples/crossing.json`. Three students and a single-seat bottleneck by themselves give no incidence estimate.

## V1 · Paired finite-market experiment

Implemented separate IA and DA assignment routines, fixed complete priorities, strict partial preference validation, identified blocking edges, true-rank metrics and exhaustive adjacent-deviation replay. The CLI accepts user JSON and gives assignments plus every profitable adjacent report. Wrote the protocol before measuring. SHA-256 of the frozen text is `dd391afec1504afcf670fa2a3f60958d8529f11bc7039c9144ed8d35f52b24fb`.

Run `python -m unittest discover -s tests -v`, `python study.py --out /tmp/seatforge-reproduction` and the three comparisons in the README. Seven tests passed on Python 3.12.14. Across 4,500 exhaustive and 120 seeded markets we observed zero DA stability exceptions or beneficial adjacent reports. The primary paired effect on Boston was +4.14 percentage points, below the protocol's +10 point threshold. The evidence includes all per-seed negative and zero effects, raw exhaustive outcomes, inputs and separate denominators. Restricting the report set to single adjacent swaps is the main methodological gap for the next research phase.

## V2 · Replay a missed gain from independent review

Three independent reviewers assessed fixed V1 commit f843ec1e91d215313b5f676cd75ed59bdec72b54, project tree 357aef0a02748690788d7b11dff9539686da3cab. Methods checked separate IA/DA and blocking oracles on 240 markets and reconstructed both bootstrap intervals. Scholar also checked that moving S0 before truncation changed 236 acceptable sets in 720 paired rows. Replica reproduced all three evidence files and found 69 adjacent beneficiaries versus 79 beneficiaries under unrestricted same-list permutations in 400 additional four-student markets. The archived corpus, preregistration and H1 decision remain reproducible.

Replica's market 59 is now an executable fixture. The new CLI replays an arbitrary strict partial report by one student, computes both outcomes from their true rank and flags benefits missed by their adjacent scan. Replay student 1 at the command below. Boston changed from unmatched (true rank 4) to school 0 (true rank 3); both adjacent swaps gave no improvement. DA remained unmatched. The additional tests cover malformed reports, omissions and empty reports. Nine tests passed at V2. This replay demonstrates that a gain exists for a given changed report; the set of all reachable outcomes needs a separate diagnostic.

```sh
python -B seatforge.py examples/missed-adjacent.json --replay 1 '["0","2","1"]'
python -B -m unittest discover -s tests -v
```

## V3 · Complete Boston reachability under a fixed profile

Implemented the first-round criterion, a school-by-school competition count, every attainable school, and a best acceptable school plus an explicit report that attains it. The outside option remains available via an empty list. The unrestricted small-market checker uses a separate greedy engine to enumerate every strict partial report over every school, including originally unlisted schools and arbitrary omissions. The panel study also replays every best report, including ones where no improvement exists.

Run `python -B seatforge.py examples/missed-adjacent.json --frontier` and `python -B frontier_study.py --out /tmp/seatforge-frontier`. The exhaustive panel covered 67,500 individual reports across 4,500 markets. The 400-market independent review stream covered another 25,600. All reachability sets, best acceptable assignments and examples matched. In 2,880 panel student observations every best report achieved its prediction. Full-report comparisons found 426 student-market observations with a strict gain, of which 49 escaped the adjacent scan. The restricted V1 hypothesis and its failed threshold remain a separate primary result.

Reproduce both studies and compare the six files using the README commands. The three independent V1 reviews predate this extension. This follow-up studies a single fully informed student and relies on immediate, irrevocable acceptance with fixed responsive priorities; its cutoff argument requires those assumptions.
