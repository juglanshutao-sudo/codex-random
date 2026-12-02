# When the sampling interval locks to the signal

The original synthetic workloads favored sampling every 16th arrival on average. An independent reviewer then supplied a ramp that repeats every 16 arrivals, on which that method always sees the same value. We treated their example as a known positive control and tested whether the mechanism predicts error on other periods.

**Result.** Across the held-out periods 32, 48 and 64, fixing the sampling offset increased mean rank error by **10.325 percentage points** relative to resetting it every block. Across the coprime controls 15, 17, 31 and 33 the fixed offset had **0.320 points lower** error on average. The difference between these gaps was **10.645 points** (95% paired bootstrap interval **10.418–10.876**). It exceeded the predeclared 6-point threshold and had a positive lower endpoint. The coprime negative-control gap also satisfied its +2-point ceiling. These claims describe the stated integer ramps and query design. [Predictions frozen before the run](resonance-protocol.md) · [Machine-readable decision](../evidence/resonance/summary.json)

| Ramp period | Distinct levels visited by fixed sampling in 2048 arrivals | Fixed error | Reset error | Fixed minus reset (points) |
|---:|---:|---:|---:|---:|
| 15 | 15 | 1.434% | 2.751% | −1.317 |
| 16, known control | 1 | 35.410% | 3.011% | +32.398 |
| 17 | 17 | 2.438% | 3.104% | −0.666 |
| 30 | 15 | 1.380% | 2.930% | −1.550 |
| 31 | 31 | 3.431% | 3.159% | +0.272 |
| 32 | 2 | 20.572% | 3.398% | +17.175 |
| 33 | 33 | 3.690% | 3.258% | +0.432 |
| 34 | 17 | 1.835% | 3.125% | −1.290 |
| 48 | 3 | 10.347% | 3.258% | +7.088 |
| 64 | 4 | 9.526% | 2.813% | +6.713 |

For a period P, the fixed policy visits P/gcd(P,16) distinct levels after a complete orbit. At P=16 its selected value is (sensor offset + ramp origin) mod 16. The mean error for captured level 0 was 73.6%, versus 14.4% for captured level 14, averaged over seeds, windows and the three requested quantiles. Sweeping all offsets protects the aggregate from one especially lucky starting alignment. The known period-16 positive-control gap of 32.398 points exceeded the predicted 15 points. The raw rows exhibit the exact orbit size on every 2048-arrival suffix.

Both methods select exactly one point per complete 16-arrival block. The reset variant draws the block's offset again. It shares the same first offset and number of possible selections. On a partially included oldest or newest block, its selected point may or may not fall inside the window. Both methods filter timestamps exactly. The equal-weight quantile of a sorted sample uses rank ceil(p × sample count). The loss checks the corresponding estimate's tied-rank interval in the complete suffix. All 115,200 estimates were present.

## Reproduce and audit

From the project directory, the commands below recreate the follow-up data and independently recompute each stored selection and rank score from the declared ramp origins and block shifts. The check also calculates the primary contrast from the raw rows.

```sh
python3 -B resonance.py --out reproduced-resonance
python3 -B verify_resonance.py
python3 -B verify.py
```

- [Compressed raw CSV](../evidence/resonance/queries.csv.gz) contains one row per seed, period, initial sensor phase, phase policy, query end, width and percentile. It includes the exact rank target's value, estimate, active and distinct sample counts, and loss. Parse it with Python's gzip and csv modules.
- [Input origins](../evidence/resonance/origins.csv) identify all 80 deterministic 4096-arrival ramps. [Reset offsets](../evidence/resonance/reset_schedule.csv) contain every block shift. The generator is x[t]=(t+origin) mod P. These two tables fully specify the source values and the selected timestamps.
- [Period and percentile results](../evidence/resonance/periods.csv) include the range of eight per-seed means. [Paired contrast inputs](../evidence/resonance/contrasts.csv) hold the eight replicate-level differences used by the bootstrap.

This follow-up uses eight independent replicate IDs and all 16 initial sensor phases. Sharing phase shifts across periods within a replicate makes the contrast paired. The interval resamples those eight replicate vectors. Periods, query times and initial phases remain fixed. Consequently, it says little about how frequently production traces exhibit these periods. The two intermediate periods 30 and 34 share a factor of two with the sampling interval, yet both favored fixed sampling. Coverage alone therefore cannot predict the winner of a finite-window quantile comparison. Noisy, multicomponent and drifting periods require separate experiments.

The original registered comparison retained its original estimators, seed schedule, data and decision file. After adding the follow-up, the complete original 24-seed run regenerated all three original result files byte-for-byte. [Original experiment and controls](../README.md)
