# V3 · conditional resampling variance, forecasts and observed updates

The fixed-cloud counterexample and the inconclusive room-temperature comparison left an open question. How much initial resampling error carries through future unobserved steps, and how does a new observation alter it? The new prespecification fixes phase mixtures, particle counts, observation scenarios, horizons, simulation size, uncertainty and seed. The original preregistration, inputs, decision rule and reported result are preserved. [V3 prespecification](stress-preregistration.md)

## Why the bridge has an analytic answer

Each pair of equally numerous cool and warm particles fills two strata. Under a shared systematic offset, exactly one of its two phases can include the cool particle. Reversing a pair flips that phase. At cool-first fraction p, the two aggregate temperatures become 23−2p and 21+2p °C, each with probability 1/2. The target is 22 °C, so variance is (2p−1)². Stratified offsets are independent and give 2/N for every pair layout. Multinomial draws give 3/N for the fixed atomic law. Sorting groups all cool particles together and exactly hits the cool mass for both stratum methods at the studied sizes.

With forecast recursion x′ = 20 + φ(x−20) + q ε, the error of the sample mean has variance V′ = φ²V + q²/N. The child innovations are iid and independent of the ancestors. Thus the order-dependent contribution shrinks by φ² every unobserved step, and the process-noise term contributes equally in expectation. More particles reduce the process-noise contribution, while a coherent systematic phase at fixed p can survive any N. In the new 512-replicate study, all 288 finite-simulation comparisons met the prespecified five-standard-error calibration tolerance. Some no-noise cells are mathematically deterministic. [147,456 raw forecast errors](../evidence/stress_forecasts.csv.gz) · [cell results](../evidence/stress_forecast_cells.csv)

## One reading after a four-step gap

At h=4, q=0.35 °C, the exact state law is a Gaussian mixture with weights 1/4 and 3/4 and component means obtained by propagating 19 and 23 °C. For each fixed observation, reweight each component by its Gaussian predictive density, update its mean with the linear-Gaussian measurement equation and average the updated means. The weighted particle mean is compared with this conditional reference. The separate audit integrates each of the six posterior densities over a fine temperature grid to verify the reference. [110,592 raw posterior-mean errors](../evidence/stress_updates.csv.gz) · [216 cell results](../evidence/stress_update_cells.csv)

Reported paired differences subtract balanced (p=1/2) systematic squared errors from fully aligned (p=1) systematic squared errors within each repetition. The 12 intervals use ±1.96 paired Monte Carlo standard errors; they quantify simulation noise on these conditional comparisons. Every tested point estimate was positive, but the N=64, y=24, r=0.8 interval included zero. For the same budget and noise level, y=20 produced a difference of 0.640 °C². Half of the fully aligned draws exclude all cool ancestors while the balanced layout retains the target cool fraction on both phases. This helps explain the stronger penalty for a cool reading in this fixture. The deliberately chosen pair orientation and fixed readings control conditional difficulty. They provide no real-room prevalence estimate, universal ranking or new confirmatory test of the original precision-regime hypothesis. [Paired conditional contrasts](../evidence/stress_phase_contrasts.csv)

## Reproduction

```sh
python3 -B stress.py --out /tmp/particle-order-stress
python3 -B stress_audit.py
python3 -B verify.py
```

The first command emits the new raw and summary tables. The second audits the bundled evidence against a separate recursive variance calculation and numerical integration. The last command audits both studies and reruns them in fresh temporary directories. PCG64 uses seed 20261202. Stream 601 draws paired resampling uniforms by budget; stream 602 generates future innovations by budget and time. Trials are independent within every cell, while paired settings reuse the same innovations and offsets.
