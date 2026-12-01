# P14 independent model and workflow review

Reviewer `/root/field_review`, implementation owner `/root/p14`. V1 `reed.py` SHA-256 `d376e5036fc0fdf67852d667938c614965453bb134ab2fccf7375e07de1ff243`. Commands below ran in the project with fresh output paths under a temporary directory.

- Ran `python3 -B -m unittest discover -s tests -v` (six passed), then `python3 -B reed.py evaluate evidence/alice.model.json data/heldout.txt -k 3`. Compared its complete stdout to the saved report with `cmp`; they matched. I obtained 387 lines, top-three hits on 169 lines, boundary F1 0.862954 against 0.803242 for longest match. This is one held-out section of one book.
- Ran `python3 -B reed.py train data/workshop.txt --out a.json`, `inspect a.json sealamp -k 3 --json`, `correct a.json sealamp 'sea lamp' --id rv-14 --out b.json`, and `train data/workshop.txt --replay-from b.json --out rebuilt.json` through the same CLI. The top reading switched from **seal amp** (0.539816) to **sea lamp** (0.572516). Rebuilt bytes equaled corrected bytes. An incompatible reuse of ID `rv-14` and inspection of a spaced string each returned exit 2.
- **R1, evaluation provenance.** Saved V1 evaluations identified the held-out file alone. I evaluated both models on a new one-line corpus containing `seal`. The reports were byte-identical despite the difference in model behavior above. Asked the owner to identify the full model, corpus and corrections inside the report.

## V2 recheck

On `reed.py` SHA-256 `e22ad1e54db40b026a6752ee56307b90dc2d33c1d6bd4f7c10c528f55449ff4b`, reran `python3 -B reed.py evaluate MODEL single.txt` on all three models from that original V1 run. All three had the same correct one-line segmentation. The uncorrected model recorded `bebbfac09bb93800e2bcbf7ed0c243410f6a6033667cc042911b2ee3bbeee62a`, the correction and replay recorded `167756831b0f457c4e4629ffc11ed036070411fa4445f196f605aa9ee1669459`. These matched independent byte hashes, with a shared corpus hash and correction counts 0/1/1. Corrected and replay reports remained byte-identical. R1 closed.

## Independent V3 retest

Final source SHA-256 values were `b65bafc40770607411480f40d0c6889ac87ebe7184976fa507072ba5cb7c29a6` for reed.py and `79209bdfa9826660aa11f04bf3737c9d6a082cfcab0099b532a4e63fe6c2416e` for review.py. I trained a fresh nine-spelling vocabulary with ASCII and an emoji, enumerated every set of possible cuts for 32 strings, and computed their weights independently with Python's exact Fraction arithmetic. Repeated `python3 -B reed.py inspect MODEL STRING --boundaries --json -k K` with K=1 and 10. Across 262 cut-share comparisons, the largest absolute difference from exact enumeration was 1.78e-15. A separate four-line queue with two identical ambiguous lines and two singletons returned line order 1, 3, 2, 4 as expected. The public workshop command highlighted the cut after 'sea' at offset 3 with share 0.459584 and entropy 0.995282 bits.

Ran `python3 -B -m unittest discover -s tests -q` (nine passed) and `python3 -B evidence/check_queue.py`. The first 25 entropy-ranked lines contained 22 incorrect splits versus 16 in original file order. Of the 22 erroneous lines, the highlighted cut itself disagreed with gold on 13. This is a measured result for these chapters and budget. Model provenance and V3 ranked-boundary review pass the independent retest.
