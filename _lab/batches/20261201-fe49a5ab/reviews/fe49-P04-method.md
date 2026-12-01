# P04 method and implementation — fb7541c

Independent reviewer /root/p12, 2026-12-01 UTC, Linux CPython 3.12.14. Read design, phase.advance, trace, summary and cases in frozen tickcarry--fe49a5ab--p04. Replayed an isolated copy.

```sh
python -B -m unittest -v
python -B tickcarry.py study > /tmp/fe49-p12review/study.csv
cmp evidence/study.csv /tmp/fe49-p12review/study.csv
sha256sum evidence/study.csv
```

Six tests passed; 336 study rows reproduced byte-for-byte; a7dc430a1d10c41936b02551d7f50f4e6419b06aff295da2b6ee4e28a7ddbe49. All policies see identical rational inputs. Independent integer-lattice check: Random(seed) for seeds 0..49 generated 12 packets (clip choice 'AAB', frames 1..6, fps numerators 13/23/30000 and denominators 1/7/1001). Rates were selected from 1,44100,48000 after plan generation. For D=lcm of all reduced fps numerators, independent ideal increment is rate*fps.denominator*(D//fps.numerator). Absolute half-up rounding Q(u)=(2*u+D)//(2*D). Allocations used Q(acc+step)-Q(acc) in each policy's epoch, oracle Q(clipElapsed)+sum(Q(pastClipElapsed)) in independent clock and Q(globalElapsed) in continuous. All 16,264 expected cumulative ends, oracles and signed differences matched the implementation across all eight pairings. H1's bounded signed interval is correct; H2 depends on preserving clip boundaries as well as frame rates. The mixed edits study's 'edits' pattern changes clip membership too; do not interpret that versus 'whole' as an isolated packetization comparison. Current dedicated two-clip test does isolate the comparison.

Actionable robustness finding for P04 owner: Phase.set_rate keeps its unreduced common denominator permanently. After fully aligned runs, actual phase can be exactly one half yet internal state retains historical relatively prime rates; this costs unbounded avoidable integer work when rates keep changing.

```sh
python -B - <<'PY'
from fractions import Fraction as F
from tickcarry import Phase
p=Phase()
for n in [3,5,7,11,13,17,19,23,29,31,37,41,43]:
    p.set_rate(F(1,n))
    for _ in range(n): p.advance()
print(p.denominator,F(p.numerator,p.denominator))
PY
```

Observed 13082761331670030 versus reduced 1/2. Normalize remainder on rate transitions (preserve cheap steady-rate advance), then rerun the oracle and this aligned-prime probe. No correctness discrepancy on reviewed rates; no inference about hardware clocks.
