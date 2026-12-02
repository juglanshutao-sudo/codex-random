# P03 · method and implementation review

Reviewer `/root/p02` did not implement P03. Reviewed `2035f4d0a8f0782812bf5bfbdd7eb8aa818626c7:shockband--13021313--p03`. Verified the checked-out directory with `git diff --quiet 2035f4d0a8f0782812bf5bfbdd7eb8aa818626c7 -- shockband--13021313--p03`. Read protocol.md, shockband.py, assess.py, rank_probe.py, findings.md and test_shockband.py. Executed `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v`, 4/4 passed.

## Independent numerical check

Loaded results/innovations.npy. An independent Python/NumPy calculation reconstructed five selected contrasts from all 384 paths. For each evaluation day, it constructed signed observations as innovation × scenario scale, directly sorted absolute errors at indices [end−window,end) per path and used one-based rank ceil(.9(w+1)). End equaled the calibration boundary for fixed methods and the current index for rolling methods. The calendar method divided the previous errors by their own multipliers then restored the current known calendar scale. The signed interval score added separate under- and over-shoot penalties of 20 to width. Phase means were computed within each path, then paired differences and ordinary sample standard errors across paths. No production design, scoring, interval, aggregation or assessment functions were called for these checks.

|Scenario and comparison|Coverage delta|Width delta|Score delta|Maximum deviation from stored means, SEs and limits|
|---|---:|---:|---:|---:|
|rise, settled rolling49−fixed49|0.477977|6.663303|−12.429410|5.6e−17|
|stable, all rolling19−fixed199|−0.001535|0.161221|0.206919|8.1e−16|
|weekly, weekends calendar49−rolling49|0.218783|3.911984|−3.698167|0|
|pulse, early rolling49−fixed49|0.061880|1.036764|0.452219|0|
|stable, all rolling19−rolling199|−0.000577|0.164124|0.207739|8.7e−16|

Also enumerated every possible held-out rank among w+1 distinct scores for each production rolling window and compared the day-zero production radius to sorted training scores. Observed hits 18/20, 45/50, 180/200. Under iid continuous scores the held-out rank is uniform. Independent Gaussian central coverage gives 2 Φ(Φ⁻¹(.95)) − 1 = 0.8999999999999997. The target is excluded in the implementation. The calendar multiplier and oracle assumptions are disclosed.

## Finding and evidence

The stable H3 contrast changes both the update policy and the window length. The frozen raw comparison supports its operational claim (rolling19 has greater score than fixed199). The protocol also attributes the difference to estimating a tail with fewer examples. To justify that mechanism, surface the existing same-update rolling19−rolling199 contrast in findings; it yields +0.207739 score with the above independent reconstruction. This is a reporting/attribution issue, not a failed H3 threshold. Include it as a secondary mechanism check without altering H3. Core calculations, pairing, rank controls and temporal alignment pass this review. This is a numerical review of the specified process and simulated paths; real forecast misspecification remains outside scope.
