# P02 independent reproduction review

Reviewer: independent reproduction and counterexample reviewer, agent `/root/reproduce`. Snapshot: `7908993f516569728601acf819a6b6806ee8e62b`. I used a private copy of the extracted snapshot and ran the following from its project root. Python was CPython 3.12.14 on Linux.

## Commands and evidence

```sh
python3 -B splice.py trace examples/channel.json examples/deletion.json > trace.json
cmp trace.json evidence/trace.json
python3 -B splice.py law examples/channel.json --horizon 12 > law.json
cmp law.json evidence/law.json
python3 -B oracle.py
python3 -B -m unittest -v
python3 -B experiment.py --out reproduced
for f in paired.csv exhaustive.csv survival.csv summary.json; do cmp "reproduced/$f" "evidence/$f"; done
sha256sum reproduced/*.csv law.json
```

All six tests passed. Every comparison matched. Raw SHA-256 was `852eeb4eae852cfb6ddec767b6e6285ecc1b75012488e2a6549eac8597347734` for 2,048 paired trials, `d8e989bad5efcacfe07bfc23239450a70ce7e64b5afd088c4fb9116e46272452` for the 4,608 exhaustive cases and `b277c2eb71bdf5370d45c30ea230d48ecab17d874f38b5ccbb687cf8c22fa8be` for the law. After four bits 52 L and 502 M trials remained unrecovered. At horizon 12, 0 L and 56 M were censored. The capped mean difference was 3529/2048. Exhaustive comparison gave 0 disagreements and 1,331 EOF censors. Exact four-bit tails were 1/36 and 127/504. The L tail at 12 remained positive, 5/145152. The published example reference parser gave original coordinates 3, 9, 9.

## New comparison on a different tree

I used a five-symbol tree with codewords 00, 01, 10, 110, 111 and matching integer weights 2, 5, 3, 2, 1. For each initial word and offset I enumerated every ordered five-symbol continuation with Python's `itertools.product`. A reviewer whole-word parser consumed the damaged string from coordinate zero. I intersected its boundary set with the true boundaries shifted by the deletion, then accumulated unresolved mass separately at each horizon. Each path's numerator was initial-symbol weight times the five continuation weights. The common denominator was 29 × 13⁵.

```sh
python -B -c "from law import exact_survival; w=['00','01','10','110','111']; print([str(x) for x in exact_survival(dict(enumerate(w)),dict(enumerate([2,5,3,2,1])),5)])"
```

All 37,500 enumerated paths contributed. The independently counted tail fractions for t=0 through 5 were 1, 27/29, 316/377, 281/377, 254/377 and 230/377. They matched the exact-law command at every horizon. This input forces a tail probability of one at t=0 because every codeword has at least two bits.

**Decision.** Approve reproduction for the fixed paired sample and declared single-deletion iid law. General channel rates and indefinite-delay behavior fall outside this check. No finding requires an owner, fix or retest.
