# P03 independent reproduction review

Reviewer: independent reproduction and counterexample reviewer, agent `/root/reproduce`. Snapshot: `7908993f516569728601acf819a6b6806ee8e62b`. I used a private copy of the extracted snapshot and ran the following from its project root. Python was CPython 3.12.14 on Linux.

## Commands and evidence

```sh
python3 -B -m unittest -v
python3 -B study.py rerun
diff -r evidence/panel rerun
python3 -B audit.py rerun
python3 freefield.py replay examples/preserve-large.csv --capacity 11 --ledger > check-ledger.csv
cmp check-ledger.csv evidence/example-ledger.csv
python3 freefield.py replay examples/preserve-neighbor.csv --capacity 14
python3 -B native/analyze.py evidence/zlib-lifetimes.csv > measured-results.csv
cmp measured-results.csv evidence/zlib-results.csv
cc -std=c99 -O2 -Wall -Wextra -Werror native/capture.c -lz -o capture
./capture > recaptured.csv
cmp recaptured.csv evidence/zlib-lifetimes.csv
sha256sum rerun/* recaptured.csv measured-results.csv
```

All six tests passed. All byte comparisons matched. The archive includes 40,960 lifetimes in 128 traces. Replay at three capacities produced 384 paired rows. The occupied-cell oracle agreed on all 491,520 event tuples. SHA-256 of traces.csv.gz was `adf960c8597840d8210f463816eddf95f1d1def98c5f3f5b059b89bed2726bac` and paired CSV was `4f6ae4ed18d1a8c253e4a66d5001d715b044b0ed15a3c77f711c4ef8bdde78d9`. Mean best-minus-first fragmentation rejection deltas per 1,000 offers were −26.9531, −9.1797, −1.0254 for mixed and −29.1504, −14.4043, −6.2012 for phased. In the 14-unit hand fixture best fit rejected one request and first fit admitted all six.

Native zlib 1.3.1 reported 48 roundtrips, 240 allocations, and 480 callbacks. New trace SHA-256 `c4467a13e7bdf6bb324d88b52873b96fd4601726d6c47289021d0baf44101a7d`. Peak was 795,136 bytes. Both policies incurred 17 capacity rejections at 75% and zero at 100% or 125%. Fragmentation rejections were zero throughout.

## New exhaustive small-arena check

A reviewer Python harness used `itertools.product(range(9), repeat=4)` to enumerate arrivals at ticks 0 through 3 with independently chosen sizes 1,2,3 and lifetimes 1,3,5. I compared both policies at capacities 4,5,6 against a fresh cell-array model. For each pre-state it tested possible start indices in the whole arena, chose the lowest address or the minimum (hole length,address) tuple, updated owner labels, and derived free count and largest hole from the labels. It compared all eight fields of each yielded event with `list(replay(requests, capacity, policy))`, including ignored releases and same-tick reuse. All 39,366 policy runs (314,928 event tuples) agreed.

**Decision.** Approve reproduction of the fixed panel and measured zlib transfer. The ABI and scheduled lifetimes limit generalization from the native case. No finding requires an owner, fix or retest.
