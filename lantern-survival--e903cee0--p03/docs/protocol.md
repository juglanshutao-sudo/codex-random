# Protocol and sources

## Question

How many of the first 12 days does a simulated device operate before failure? When observation stops early for some devices, compare the area under the pooled Kaplan–Meier curve to (i) averaging only observed failures and (ii) treating every observation end as a failure. Each result estimates a duration in days. Population truth is E[min(T, τ)]. “Complete case” here deliberately means observed failures only, including failures recorded after τ with time clipped at τ.

## Design specified before the sweep

Lifetimes T are positive integer days. Independently for each device, a fair coin selects a geometric lifetime with daily failure probability 0.35 (fragile) or 0.06 (durable). The analytic target is half the sum of (1−(1−p)^τ)/p over the two failure probabilities. Also retain each cohort's full-data mean of min(T, τ) as a paired oracle. Device classes and latent lifetimes are hidden from estimators. Evaluate n=60 and 360, τ=4, 8 and 12, and 64 cohort seeds. Reuse a cohort's lifetime and uniform withdrawal draws across mechanisms. Different horizons and mechanisms on that cohort are dependent.

A device fails observably when T ≤ C, including equality. All follow-up durations are measured from device entry.

| Follow-up mechanism | Scheduled observation end C |
| --- | --- |
| Full | Follow to failure |
| Day 12 | Common administrative end at day 12 |
| Independent | End at day 3 or 12 with equal probability |
| Fragile early | Probability of day 3 is 0.8 for fragile and 0.2 for durable |
| Durable early | Reverse those probabilities |

Both dependent mechanisms have the same marginal distribution of scheduled observation end as the independent mechanism. Actual censoring fractions can differ. Test whether independent follow-up permits small pooled KM bias and whether preferentially shortening follow-up in either class changes its direction. A persistent bias above 0.20 days in either dependent condition refutes a general claim of pooled KM robustness. Treat early risk-set exhaustion as an unavailable KM estimate if survival remains positive before τ. Complete cases with no observed events have no estimate. Report defined counts. Use mean error, RMSE and Monte Carlo standard error across seeds within each cell. Inspect mixed event/censor ties and compare on a paired cohort oracle.

## Sources consulted

- Kaplan & Meier (1958), “Nonparametric Estimation from Incomplete Observations,” §§1–2. We used the product-limit risk set and the convention for failures observed on the withdrawal day. The generator specifically observes these failures. [Original paper](https://jhanley.biostat.mcgill.ca/bios601/SurvivalAnalysis/KaplanMeier1958.pdf)
- Royston & Parmar (2013), “Restricted mean survival time,” Methods, eq. 1. Their finite-horizon estimand gives both our analytic truth and the step-curve integral. The study here uses one device population and reports operating days. [Paper](https://doi.org/10.1186/1471-2288-13-152)
- Willems et al. (2018), “Correcting for dependent censoring in routine outcome monitoring data,” retrieved abstract. Their simulations vary censoring dependence through shared predictors. We use a latent device class affecting withdrawal and lifetime, then reverse its association as a falsification test. No weighting method is implemented in V1. [Article abstract](https://pubmed.ncbi.nlm.nih.gov/26988930/)

The term “small” for independent error was descriptive. The study had no prospectively specified finite-sample equivalence margin for that condition. The 0.20-day threshold applies only to the dependent-censoring falsification. The population comparator and within-seed contrast precision were added after reviewers examined V1.
