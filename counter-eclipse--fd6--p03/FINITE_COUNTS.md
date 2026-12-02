# How much branch information does a count contain?

The registered experiment asks whether the ratio estimator can identify the correct side of the detector response. This supplementary design calculation asks what can be learned when there are **exactly two known candidate incident fluxes**, x = 0.5 and its matched upper root 1.756431…, with equal prior weights. The user chooses exposure duration, transmission and the open fraction. The output gives the minimum probability of selecting the wrong candidate under those assumptions. The calculation is for a stationary prolongable counter with independent open and filtered arms.

## A finite probability law

Use one dead time as the unit of time. Let r = x exp(−x) be the output rate and N the number of detections in [0,T). Consider k ordered Poisson arrival times. All k can be detections only when neighboring times are at least one unit apart. Once that holds, the k preceding silence windows are disjoint. The joint detection density is xᵏ exp(−kx) = rᵏ. Stationary initialization supplies the pre-zero part of the first silence window.

Subtract 0, 1, …, k−1 from the respective ordered times. The remaining ordered simplex has volume (T−k+1)ᵏ/k! when its length is positive. Thus the binomial factorial moment bₖ = E[choose(N,k)] is [r(T−k+1)]ᵏ/k! for 1 ≤ k ≤ ceil(T), with b₀ = 1. Counts have finite support because of the dead time. The count probability generating function follows directly from the binomial expansion,

```text
G(z) = E[zᴺ] = Σ bₖ (z−1)ᵏ .
P(N=n) = coefficient of zⁿ in G(z).
```

For example, with T = 2 and r = 0.3, the probabilities for n = 0,1,2 are 0.445, 0.510 and 0.045. Their mean is 0.6 and variance 0.33. When T ≤ 1 the distribution reduces to Bernoulli(rT).

All coefficients depend on x only through r. Matched open rates therefore yield *identical distributions of the total count* at any duration, strengthening the original mean-map observation for this stationary ideal model. This statement covers the single count observed over a fixed interval. The derivation uses no independence approximation between recorded detections.

## Compare acquisition designs

With candidate masses pₗ(n) and pₕ(n), choose the larger conditional mass for each possible count. Under equal priors, error probability is ½ Σ min(pₗ,pₕ). Ties can go to either side. In the split design the open arm is independent and has the same mass under both candidates. It cancels in the likelihood ratio, leaving the shorter filtered observation. Full-time filtered uses the same filter for the full duration.

| T | Transmission | Open-only error | Split error (half open) | Full filtered error |
|---:|---:|---:|---:|---:|
| 10 | 0.35 | 50% | 28.364% | 18.933% |
| 30 | 0.35 | 50% | 13.892% | 6.736% |
| 100 | 0.15 | 50% | 5.815% | 1.400% |
| 100 | 0.35 | 50% | 2.683% | 0.305% |
| 100 | 0.70 | 50% | 12.006% | 4.679% |

Among the three tabulated transmissions, 0.35 gives the lowest full-filtered error at each of the four tested durations. At T = 1000, the full-filtered error for a = 0.35 is approximately 1.18 × 10⁻¹⁸. This is a model calculation involving rare tail counts. The simulation gives no empirical verification of an error probability that small. Unknown continuous fluxes, unknown background, calibration errors, nonstationary starts, or a different prior change the design problem. [All 12 evaluated designs](results/design-risk.csv)

## Verification

```sh
python3 -B eclipse.py design --duration 30 --transmission .35
python3 -B diagnostic.py --out /tmp/eclipse-design
python3 -B -m unittest -v
```

Coefficient translation uses high-precision Decimal arithmetic. The sum of absolute binomial-transform terms is bounded by sum(bₖ2ᵏ) ≤ exp(2rT); precision includes the base-10 log of this bound plus 96 guard digits. The internal sum-to-one and negative-mass checks use absolute tolerance 10⁻⁷⁵. Tiny negative roundoff within that tolerance is clipped to zero. The finite law is analytic; reported values use numerically evaluated coefficients. The operation count is quadratic in ceil(T), and the CLI supports T ≤ 2000. The high matched incident flux for the diagnostic is calculated at 110 decimal digits. The experiment uses binary64.

The four new likelihood tests check a short Bernoulli case, the two-event example, mean and variance, matched unfiltered rates, and limiting allocations. Separately, 4,000 new event timelines at each true flux were simulated at T = 16 and a = 0.35. Maximum absolute CDF discrepancies were 0.0160 and 0.0094, below the per-flux 99% Dvoretzky–Kiefer–Wolfowitz bound 0.0257. The likelihood classifier made 1,065 wrong decisions in 8,000 trials (13.31%), against 13.58% predicted. The simulation and coefficient calculation share the physical assumptions and use different computational mechanisms. [Histogram and theoretical probabilities](results/likelihood-check.csv) · [Numerical controls](results/likelihood-check.json)
