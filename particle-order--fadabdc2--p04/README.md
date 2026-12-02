# Particle Order · 粒子排序与室温估计

Sorting one weighted temperature cloud changed the systematic resampler’s squared error from **1 °C² to zero** at 16, 64 and 256 particles. In a simulated room with a precise thermometer, the prespecified comparison at 16 particles was **inconclusive**. Sorted stratified resampling reduced observed Kalman-reference RMSE from 0.149 to 0.143 °C against native-order multinomial resampling. The paired difference in MSE was −0.00173 °C², with a 95% trajectory-bootstrap interval of [−0.00406, +0.00051] °C².

![Simulated and theoretical resampling MSE and paired tracking results](evidence/main-result.png)

On the left, dots are simulated MSE and lines are analytic values for an alternating cloud. On the right, points are paired mean differences and lines show descriptive 95% intervals over trajectories. Orange identifies the only prespecified sequential comparison. Read the complete [fixture table](evidence/fixture.csv), [tracking scores](evidence/tracking.csv) and [paired intervals](evidence/contrasts.csv).

## Replay

From this directory, use CPython 3.12 with NumPy 2.3.5. A complete replay writes the simulation to a new directory, preserving the bundled evidence. The verification command audits the published raw rows and runs the experiment again in a fresh temporary directory.

```sh
python3 -m pip install -r requirements.txt
python3 -B experiment.py --out /tmp/particle-order-replay
python3 -B verify.py
```

For a fast example, run `python3 -B spike.py`. Inspect the four rows of ancestor indices. With alternating order, the 0.75 offset selects each of the eight warmer inputs twice. After sorting, the same offset selects four cooler and twelve warmer offspring. Each particle average has the same total sample size. [Example output](evidence/v0.csv)

## What to examine

- **One weighted cloud.** Each particle at 19 °C has half of a uniform particle’s weight. Each particle at 23 °C has one and a half times that weight. The total cool probability is 1/4 and the weighted mean is 22 °C. Multinomial offspring are independent, stratified offspring use independent offsets in adjacent CDF strata, and systematic offspring reuse a single offset. The alternating layout aligns all its cool intervals at the same half-stratum phase. In the sorted layout, the cool/warm cutoff is an integer stratum boundary. The shuffled layout is fixed once per particle count. [All 55,296 resampling outcomes](evidence/fixture_runs.csv.gz)
- **Three synthetic rooms.** Temperature reverts toward 20 °C with coefficient 0.9. A quiet room has process and measurement standard deviations of (0.15, 0.80) °C. The precise-sensor room uses (0.55, 0.20) °C. The dropout room uses (0.35, 0.50) °C and withholds observations at steps 17–28. All 48 independent paths in each regime are shared by the six method/order combinations and two budgets. Particle forecasts, input temperatures and exact Gaussian posterior means are available by time step. [Configuration](config.json) · [inputs and reference](evidence/inputs.csv.gz) · [particle estimates](evidence/estimates.csv.gz)
- **Tracking accuracy.** Average squared error across 48 steps within each path, then take the square root of the mean path loss. The Kalman posterior mean measures particle-approximation error. The simulated latent temperature includes the thermometer’s irreducible uncertainty. The contrast table uses 2,000 paired trajectory bootstrap draws per regime/budget. Within-method sorted-versus-native contrasts accompany comparisons with the multinomial baseline. [Path scores](evidence/paths.csv) · [experiment protocol](docs/preregistration.md)

## Interpretation and scope

The one-step result is a numerical replication of the published interleaved-particle counterexample. Independent errors in separate strata average out; a common offset can synchronize every cool particle. Over an entire filter, random propagation and new observations change the cloud. As a descriptive comparison, in the quiet room at 16 particles, the sorted-minus-native stratified MSE difference was −0.00157 °C² [−0.00279, −0.00039]. At 16 particles in the precise room, even the prespecified comparison with native multinomial sampling remained unresolved. Multiple secondary intervals are exploratory. One fixed shuffle per size cannot measure variability across shuffles. These results concern finite budgets in a scalar, correctly specified synthetic model. Sensor calibration, real-room thermal physics and high-dimensional ordering need separate evidence.

## How long does an ordering error survive?

A follow-up experiment reversed the orientation of selected cool/warm pairs without changing any state or weight. Let p be the fraction of pairs with the cooler particle first. For systematic sampling, the two possible temperature errors are ±(2p−1) °C. All pairs aligned (p=1) gives a squared error of 1; evenly mixed orientations (p=0.5) give zero. An interval without observations transmits exactly 0.9²ʰ of that initial variance after h steps. Independent process noise adds the same expected variance to each ordering. All 288 prespecified forecast cells agreed with the analytic prediction within their calibration tolerance. [Follow-up protocol](docs/stress-preregistration.md) · [complete forecast table](evidence/stress_forecast_cells.csv)

| Missing-observation steps, N=64, q=0.35 °C | Fully aligned systematic MSE (°C²) | Balanced systematic MSE (°C²) | Analytic difference (°C²) |
|---:|---:|---:|---:|
| 0 | 1.0000 | 0.0000 | 1.0000 |
| 1 | 0.8172 | 0.0018 | 0.8100 |
| 4 | 0.4372 | 0.0052 | 0.4305 |
| 12 | 0.0916 | 0.0104 | 0.0798 |

A reading at step 4 changed the size of the difference. At N=64 and sensor SD 0.8 °C, full alignment added 0.640 °C² of estimated conditional MSE for a fixed reading of 20 °C (Monte Carlo SE 0.026). At 24 °C the difference was 0.00037 °C² (SE 0.00111). Half of the fully aligned draws omit the cool component entirely, so a reading near that component can expose the loss. The six chosen readings/noise settings are conditional scenarios. Their frequency in real buildings is unknown. [All 12 paired contrasts](evidence/stress_phase_contrasts.csv) · [scientific interpretation and reproduction](docs/phase-bridge.md)

Run the extension with `python3 -B stress.py --out /tmp/particle-order-stress`. The main acceptance command also audits and replays these outputs. Three independent V1 reviewers identified floating-point endpoint errors. The repaired sampler matches all 144 boundary probes and reproduces the registered numerical data byte for byte. [Review resolution](docs/review-resolution.md)

## Provenance and verification

The simulations, source code, tables and figure were created for this project. All data are synthetic. The study redistributes no external data, illustrations or paper text. Dependency NumPy uses the BSD-3-Clause license. Optional figure rendering uses Matplotlib 3.10.8 under the Matplotlib license: `python3 -B figure.py`. Scientific references, implementation choices and specific comparison boundaries are documented in [methods and references](docs/methods.md). Release conditions and checks are recorded in [stage history](docs/stages.md). The recorded [run environment](evidence/run.json) includes the full configuration. Development used a fixed preregistration, test-first inverse-CDF checks, Python/NumPy, and a separate evidence audit.

[Independent review and verified code revision](docs/review.md) · [Project record](project.json)
