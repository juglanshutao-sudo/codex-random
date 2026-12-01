# Competing Clocks · frozen reliability study

Batch 20261201-d87c50, slot P04. Owner /root/p04. Written before any implementation, pilot or confirmatory run.

## Question and design

A test stand follows a fleet of identical, nonrepairable machines. A bearing failure (cause 1) and a controller failure (cause 2) each permanently remove a machine from service. Of machines initially installed, what fraction will experience a bearing failure first by five time units? Aalen–Johansen (AJ) weights each cause-specific increment by overall event-free survival. A common shortcut censors cause 2 and reports one minus the resulting Kaplan–Meier survival (1−KM). We compare both on each *same observed fleet* with known population truth. This is a finite-sample replication and stress test of established estimators.

Use independent exponential clocks with bearing rate a = 0.12 and controller rate b as specified below. Independent right-censoring occurs at the earlier of an exponential loss-of-observation clock (rate 0.035) and an administrative stop. For a run with positive rates, the probability of first bearing failure by t is a/(a+b) × [1−exp(−(a+b)t)]. For independent latent clocks the counterfactual bearing-only risk is 1−exp(−at). Their difference quantifies an estimand mismatch even with unlimited data.

| Scenario | Controller rate b | Administrative cap |
|---|---:|---|
| strong | 0.20 | 6 for every unit |
| weak | 0.005 | 6 for every unit |
| staggered | 0.20 | independently 2 with probability 0.75, otherwise 6 |

For each scenario use 512 independent pseudorandom fleets of 320 units. For scenario index j in table order starting at zero and replicate r = 0…511, set the Python Random seed to 2026120104000 + 1000j + r. For each unit draw four independent uniform variates, in order, for bearing, controller, observation loss and cap allocation. Use inverse CDF −log1p(−U)/rate. In deterministic ties prefer cause 1, then cause 2, then censoring. In the estimator group all observations at the same time. The immediately preceding risk set includes on-time censors and both types of failure. Report at horizons 1, 2, 3 and 5, including events at the horizon. Fleets are the units of inference. Measurements at different horizons on a fleet share observations.

## Registered decisions at five time units

All quantities are probability differences. 0.01 is one percentage point. Compute four two-sided Monte Carlo normal intervals, each mean ± Φ⁻¹(1−0.05/8) × (between-fleet sample SD)/√512. Bonferroni gives an approximate simultaneous 95% target. They quantify simulation error in *mean performance*, not individual-fleet sampling intervals.

| ID | Scenario | Across-fleet quantity | Support condition |
|---|---|---|---|
| H1 | strong | Mean signed bias of AJ relative to first-failure truth | interval strictly inside (−0.01,0.01) |
| H2 | strong | Mean paired difference in absolute error, 1−KM minus AJ relative to first-failure truth | lower bound above 0.04 |
| H3 | weak | Mean paired difference (1−KM) minus AJ | interval strictly inside (−0.01,0.01) |
| H4 | staggered | Mean signed bias of AJ relative to first-failure truth | interval strictly inside (−0.015,0.015) |

An interval lying strictly beyond a required equivalence boundary, or fully below H2's margin, contradicts the respective hypothesis. Other margins crossings are inconclusive. Report each separately, including negative results. No selection by performance or extra simulations after seeing outcomes. All scenarios and horizons receive descriptive bias, MAE, RMSE, paired difference in MAE and remaining risk counts. Theory supplies the useful benchmark for the weak-competition limit.

## Data quality and limits

- Invalidate a registered endpoint with incorrect fleet size, missing or duplicated trial, nonfinite output, broken probability conservation or a horizon beyond all observations while estimated event-free probability is positive. If the last observed time equals the horizon, that horizon is included. Never extrapolate a probability after study support ends; retain and enumerate unsupported rows.
- On a five-unit hand fixture at t=1, observe causes 1 and 2 and one censor tied. At t=2, the remaining two units give one cause 1 and one censor. AJ cause 1 should move from 1/5 to 1/2. Cause-2 incidence remains 1/5. The cause-1-only product limit should move from 1/5 to 3/5. Verify row-order invariance, no competitors, all censoring, and behavior beyond support.
- Verify paired endpoints against both analytic targets, preserve observed records and seed-level output, and provide a command to reconstruct one fleet. Simulated censoring is independent. Neither physical component reliability nor dependent censoring, repairs or load-varying hazards can be inferred from this model.
- V0 exercises the tied fixture and a disjoint pilot outside these seeds. V1 runs the registered study with raw data, analysis, figure and example. V2 closes independent reviews. V3 deepens interpretation of changing observation support and tests reproducibility of the delivered files.

## Sources and comparison

1. Putter, Fiocco & Geskus (2007), §3 and Eq. 17. The cause-specific event fraction is multiplied by survival from all causes just before each event time. Their worked example motivates our paper-and-pencil risk-set table and distinction between the two analytic targets. This package adds known generating risks and repeated paired fleets. [Paper](https://est.ufmg.br/~enricoc/pdf/sobre/Putter2007.pdf#page=12)
2. The R survival package documentation describes AJ as successive state-probability updates whose probabilities sum to one, specializing to competing risks. We use that conservation rule for every event row and test the single-cause reduction. General transition networks and participant uncertainty intervals are broader capabilities of the reference software. [survfit.formula](https://stat.ethz.ch/R-manual/R-devel/library/survival/html/survfit.formula.html)
3. The scikit-survival nonparametric API documents right-censoring as event 0 and one output per cause over unique exit times. We adopt this coding and retain both causes for auditing. Our output adds observation support, the paired alternative and generated ground truth, while the reference also supports pointwise variance estimates. [API documentation](https://scikit-survival.readthedocs.io/en/stable/api/generated/sksurv.nonparametric.cumulative_incidence_competing_risks.html)
