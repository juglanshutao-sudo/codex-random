# Lantern Survival · independent replication

Participant P12 (/root/p12), independent reproduction reviewer. Version 0b4b3d849ca8eec2028a61615239b226e2c1c1e4. Python 3.12.14. Ran from the pinned P03 directory.

```sh
python3 experiment.py --out /tmp/p12check/lantern-out
for f in trials.csv summary.csv; do cmp "evidence/$f" "/tmp/p12check/lantern-out/$f"; done
python3 -m unittest -v
python3 survival.py examples/tied.csv --horizon 5
for x in '0,1|1,0' '0,1|1,1' '3,0|3,0'; do (echo time,event; tr '|' '\n' <<< "$x") | python3 survival.py - --horizon 4; done
```

Raw trials and summaries matched byte for byte. Five tests passed. In the tied example, 4 units facing 1 failure and 1 censor on day 2 yield survival .75 then .375 on day 4. Returned restricted mean 3.875 matches independent area 2+1.5+.375. For the three adversarial samples above KM returned null, .5 and null. A failure at entry contributes zero lifetime. With no support beyond day 1, a positive tail cannot be integrated. An extinct tail can.

## Independent deterministic population comparison

Used exact fractions, with no imports from the program. At the start of day d, pre-deadline group weight is 0.5×q^(d−1). After day 3 multiply by the probability that this group remains under observation. Weight its daily failure probability by those risk masses, update survival, and sum pre-update survival for days 1–12.

```python
from fractions import Fraction as F
qs = [F(65,100), F(94,100)]
truth = sum(sum(q**d for q in qs)/2 for d in range(12))
for withdraw in [(F(1,2),F(1,2)), (F(4,5),F(1,5)), (F(1,5),F(4,5))]:
    s, area = F(1), F(0)
    for d in range(1,13):
        area += s
        risk = [q**(d-1)/2*(1 if d<=3 else 1-c) for q,c in zip(qs, withdraw)]
        s *= sum(r*q for r,q in zip(risk,qs))/sum(risk)
    print(float(area), float(area-truth))
```

Population truth 5.78777641 days. Independent follow-up gives 5.78777641 (bias 0), preferential fragile withdrawal 6.19858639 (+0.410810), preferential durable withdrawal 5.02178206 (−0.765994). The observed n=360 Monte Carlo biases −.016, +.370 and −.766 agree in sign for both informative cases and fall within 1.96 reported MCSE of the population limits. The positive/negative biases arise from different retained risk composition. This checks the declared mixture and observation schedule only. No blocking numerical defect found in these probes.
