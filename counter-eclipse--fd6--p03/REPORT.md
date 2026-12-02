# Counter Eclipse — experiment report

**In this stationary-detector simulation, the dual estimate recovered the correct incident-flux branch in 767 of 768 primary trials.** At the same acquisition budget, the full-time filtered estimate recovered all 768. An open-only lower-root policy recovered 384. The registered directional comparison with open-only held, and the secondary comparison showed no measured benefit against filtered-only on this flux pair.

## Physical mechanism

A photon arriving after at least one dead time τ of silence is counted. All arrivals restart the dead time. For stationary Poisson input λ, a preceding silent interval has probability exp(−λτ), so the output rate is r = λ exp(−λτ). With x = λτ the normalized mean peaks at x = 1. The two primary incident fluxes x = 0.5 and 1.7564312086 share normalized output 0.3032653. This ambiguity concerns inversion of the stationary mean. The experiment did not fit a likelihood to arrival times.

For an independent filtered exposure, input becomes aλ. Dividing the two rates and canceling λ gives x = log[r(aλ)/(a r(λ))]/(1−a). Substitute observed counts divided by their exposure times. Small counts make this log ratio noisy and can make it nonpositive. Filtering throughout returns two possible incident rates when its mean is between zero and the crest. Its lower root targets the truth when a·x < 1. Both primary fluxes satisfy that condition.

For a prolongable exposure the most recent pre-zero arrival is sufficient history. Its backward age is exponential. For a nonprolongable detector, busy intervals have fixed length τ, followed by an exponential waiting interval before the next acceptance. Stationary busy probability is λτ/(1+λτ). Conditional on being busy the age is uniform on [0,τ], and conditional on being idle the age since recovery is exponential. The simulator reconstructs the last accepted event from that state. Traces fill in the suppressed arrivals during the sampled busy period. Zero and finite exposures are treated explicitly. Timelines include time 0 and exclude each endpoint.

## Equal acquisition budgets

Each method has total time 1000τ, 384 seeds per flux, transmission 0.35. The dual method splits time equally. Sharing prefixes across policies gives a paired comparison, while the open and filtered streams are independently generated. Counts below use all trials as denominator.

| True x | Policy | Correct / wrong / rejected | Estimable | Median / 90th percentile absolute relative error on valid trials |
|---:|---|---|---:|---|
| 0.500 | Open | 384 / 0 / 0 | 384/384 | 4.6% / 12.0% |
| 0.500 | Dual | 383 / 0 / 1 | 383/384 | 23.9% / 59.7% |
| 0.500 | Filtered | 384 / 0 / 0 | 384/384 | 5.1% / 14.4% |
| 1.756 | Open | 0 / 384 / 0 | 384/384 | 71.6% / 73.9% |
| 1.756 | Dual | 384 / 0 / 0 | 384/384 | 4.0% / 10.3% |
| 1.756 | Filtered | 384 / 0 / 0 | 384/384 | 5.4% / 13.8% |

The paired correct-frequency gain over open-only was **49.87 percentage points**, with seed-block percentile bootstrap 95% interval [49.61, 50.00]. Against filtered-only it was **−0.13 points** [−0.39, 0.00]. All 768 primary full open measurements admitted two positive mean-equation roots; none exceeded the peak. At low flux, seed 382 gave open/filtered prefix counts 170/59. The filtered count fell below 0.35 × 170, producing the one nonpositive ratio estimate. Each primary seed block contains outcomes from both fluxes. There are 384 blocks. [Paired results](results/paired.json) · [Raw rows](results/trials.csv.gz)

## Where the budget is lost

![Fraction of valid estimates and conditional median relative error across six fluxes for two exposure lengths.](results/regimes.png)

- **Low flux.** At x = 0.03, a = 0.35, T = 100, only 23/80 ratio estimates were valid and 7/80 classified the branch correctly. Among valid estimates the median absolute relative error was 52.84 times the true flux. The count-zero categories were 7 both, 6 open only and 42 filtered only. Two further estimates were nonpositive.
- **At the crest.** At x = 1 and a = 0.35, open-only exceeded the peak in 36/80 short exposures and 40/80 long ones. An observed rate may exceed the maximum possible stationary *mean*. Rejection records that distinction. The dual estimator was finite in all 160 samples; at T = 1000 its conditional median relative error was 7.2%. Side classification has no target exactly at the peak.
- **Saturation tail.** At x = 8 and a = 0.35, open-prefix starvation rejected 71/80 ratio estimates at T = 100, falling to 22/80 at T = 1000. Every surviving ratio estimate chose the high branch. Full-time filtered returned an estimate in all 160 trials, but chose the wrong branch in all of them. At x = 4, T = 1000 the dual method had median relative error 3.0%, 4.4% and 9.6% at a = 0.15, 0.35 and 0.70. Near-unity transmission amplifies noise through the small denominator 1−a.
- **Unequal exposure.** At x = 6, T = 300, a = 0.35, allocating 25% of time to open gave 53/80 estimable dual trials. Raising the open share to 75% gave 74/80. All failures in both cells were zero open counts. The conditional median relative error changed from 5.8% to 9.7%; the valid subsets differ.

## Misspecified apparatus

Keeping the prolongable inversion but generating *nonprolongable* data changes the mean response to λ/(1+λτ). At x = 1.756, all 128 full open measurements exceeded the prolongable peak. Dual exposure returned 128 finite estimates, yet only **1/128** chose the true side, with median relative error 52.9%. At x = 6 every dual call selected the high side and its median relative error was still 79.2%. Correct branch and useful magnitude measure different outcomes.

A filter whose true transmission is b but whose nominal value is a shifts the infinite-time dual estimate to [log(b/a)+(1−b)x]/(1−a). At x = 0.5 assuming 0.35 while using 0.315 gave 4/128 rejections; using 0.385 gave none. At x = 1.756 both calibration changes retained 128/128 correct dual calls. At x = 6 the filtered-only lower-root policy gave 128/128 correct at 0.315 and 10/128 at 0.385, while conditional median magnitude errors were 78.9% and 84.9%. [All conditions and status counts](results/summary.csv)

## Finite-time likelihood follow-up

For the matched pair in this ideal model, the entire stationary count distribution for a single open interval is identical at every finite duration. This follows from the joint detection densities and a finite probability-generating polynomial. A separate known-pair decision diagnostic evaluates all possible integer counts, including zero and counts above the peak mean. At T = 30 and a = 0.35 the optimal count decisions with equal prior weights have error probabilities 50% (open-only), 13.89% (half open, half filtered) and 6.74% (all filtered). These probabilities are conditional on knowing both hypotheses. They answer a different question from estimating an arbitrary continuous flux with the registered ratio rule. [Proof, numerical evaluation and an independent-seed histogram check](FINITE_COUNTS.md)

## Controls, limits and external comparisons

An independent V0 adjacency-gap simulation at T = 50,000τ measured open rates 0.30288 and 0.30284 for the two matched truths. Filtered rates 0.14754 and 0.33198 distinguish them. [Probe](results/probe.json)

The event counter was checked against explicit blocking intervals on 126 deterministic arrival schedules and six finite-run moment controls. For a prolongable stationary process, two detections cannot be separated by less than τ. At larger separations the two Poisson silence windows are disjoint. Thus with d = min(T,τ), Var N = rT − r²(2Td−d²). At x = 1.7, T = 400 the measured mean/variance were 124.46/48.52 against 124.22/47.16 analytically. The empirical variance/mean ratio was 0.390. Across all six checks the largest absolute discrepancy in means was 0.87 estimated Monte Carlo standard errors. [Control readings](results/controls.json)

Blaj compared thresholds and detector data; this experiment changes optical transmission to obtain its second mean. Kornilov’s work includes afterpulses and count statistics; the current generator includes dead time only and has an exact finite-window variance check for the prolongable case. The SPAD correction study addresses an instrument-specific dead time; here τ and transmission are fixed inputs. External work is the physical context, and none of those device datasets were used for validation. [References and reading scope](DESIGN.md)

The 53 cells test two ideal stationary mechanisms with a known dead time, constant incident flux, instantaneous filter change and separate stationary histories. Real transient recovery, backgrounds, filter switching costs and parameter estimation are open. Reusing seed prefixes across sweep cells makes pooled sweep counts inappropriate as independent replications. The two root policies deliberately choose the lower observed root; other single-exposure likelihood estimators and priors remain untested. The reported precision describes this fixed simulation design.
