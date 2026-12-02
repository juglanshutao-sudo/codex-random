# Plateau Ledger — independent methods and implementation review

Reviewer `/root/methods`, batch 20261201-2cf221aeab, revision `fe17cb69b5f8c3859f72285c0071f2b7e3f31cdd`. I read the registration, README, implementation and tests, and extracted the specified Git blobs to a private directory. Verdict **revise numerical accumulation**. The registered synthetic conclusion survives the checks.

I ran `./verify.sh`. It exited 0 and regenerated all 576 estimator records. I compared PAVA against SciPy's weighted isotonic regression on 400 new random sets using seed 914, 1–34 levels, 1–9 normal draws per level. Maximum absolute difference was 2.22e−16. The three estimators use the same training replicates, evaluation points and interpolation, and the noisy targets use a separate random stream. The decision uses paired differences on clean targets for the eight prespecified comparisons. The zero medians for the low-noise ramp disconfirm the strict claim.

**M1, open.** Run `python ledger.py fit input.csv` with the following finite data.

```csv
x,y
0,1e16
1,1
2,-1e16
```

The CLI returns three fitted zeros. The three ordered observations decrease, so the unique isotonic solution is a single block with mean 1/3. Each merge stores one rounded float, losing the middle 1 before subtracting the large last response. This affects admissible mixed-sign inputs even when totals are representable. Retain sufficient sum precision across merges and from grouped inputs. Accept when this example gives 1/3 within 1e−15, all 400 ordinary comparisons remain within 1e−12 and the synthetic conclusions reproduce.
