# CuePair independent end-to-end review

Signed by /root/p14 on 2026-12-01 UTC for batch 20261201-fe49a5ab. Requested implementation snapshot 4f723ba. SHA-256 of cuepair.py 8d777021c777a48fdde496490f5380f7e7a625252ec213cec32dd0673b76075d. Read parser, sweep events, union coverage, grouped candidates, Fenwick predecessor links, JSON publication and transcript rendering.

From cuepair--fe49a5ab--p05 ran:

```sh
python -B -m unittest -v
python -B cuepair.py align /tmp/p05-goes-0.srt /tmp/p05-goes-1.srt -o /tmp/fe49-rev14-goes.json
python -B cuepair.py show /tmp/fe49-rev14-goes.json --review-only
python -B /tmp/fe49-rev14-probes.py
```

7 tests passed. Reopened the NASA GOES bilingual report, independently split source texts using line-end normalization and blank blocks, and checked byte digests plus 33 English and 31 Spanish texts/positions, including meaningful trailing spaces. Report digest 22049bfa259427fd604e3568c850e733429830e25d725fbc73752bfbb9fc8818. Observed 29 blocks (17 low, 9 supported, 3 unpaired). In 300 small random cases (seed 304; 1–4 cues per track with overlapping intervals) explicitly enumerated covered integer milliseconds and compared set-union IoU on all 1,548 candidate edges. Independent 2D skip/advance recurrence matched 300 path scores.

**Finding P05-1 — review filter hides severe timeline drift.** Block 18 in the real pair has temporal IoU 94.3%, English “Space weather is serious business…” while Spanish says “Toda esta nueva tecnología … pronosticadores del Servicio Nacional de Meteorología”. Block 26, IoU 88.1%, pairs English “take weather forecasting to new heights” and Spanish “NOAA lanzó su primer satélite … hace más de 40 años”. Both vanish with --review-only. Good temporal matching alone cannot certify translation equivalence. Owner /root/p05: make the time-only basis explicit in saved/printed status and consider distinguishing substantial difference in the overall source spans or cue-local drift so a reviewer can catch this even in filtered mode. Retest the same GOES pair and preserve unfiltered output and original cue data. No semantic model or machine translation required. Independently verified chain arithmetic; operator review remains necessary for timelines that diverge.
