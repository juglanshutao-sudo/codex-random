# Bridge Ratio · 桥路比值量测
Offline uncertainty propagation for a voltage-divider inverse model, in ohms and volts. Enter a nominal reference resistance, supply and measured output voltage plus explicit error sources. See how a common voltage offset changes the uncertainty budget and where a nominal Gaussian 95% interval loses model probability.

![Full-covariance interval error map](evidence/study/map.png)

## Run
From this directory, using Python 3.10+ with the dependencies below:
```sh
python -m pip install -r requirements.txt
python -m bridge_ratio case examples/divider.json --out run
python -m bridge_ratio study protocol.json --out results
python -m unittest discover -s tests -v
```
The case command emits a JSON report and 201 points of the valid-conditional quantile function in CSV, including sample extremes. The study emits map.png, its point data map.csv, complete per-cell values and stopping histories in cells.json and frozen-criterion decisions in summary.json. Each output file is replaced when its name already exists. Example outputs are checked into evidence/. See [the protocol](docs/design.md), [method sources](docs/references.md) and [results](docs/owner-report.md).

## Enter a case
Top-level rref (Ω), vin (V), vout (V) are required. Optional errors.rref, errors.shared, errors.vin and errors.vout have a nonnegative halfwidth in corresponding physical units and a distribution of uniform (default) or triangular (symmetric with mode zero). Omitted sources are identically zero. Rref and Vout must have strictly positive lower bounds and nominal Vin must exceed Vout. Inputs represent a **knowledge distribution**: a larger count cannot establish that a physical instrument obeys it. The common source is an additive offset, as can arise from a shared zero calibration. A multiplicative gain model would give different results.
 
For independent latent errors A,B,C,D in that order the physical input vector is (rref+A, vin+B+C, vout+B+D). The output is Rref Vout/(Vin−Vout). For both GUM methods use the same input marginals and Gaussian equal-tail approximation (1.959964 standard uncertainties). The main baseline carries full covariance; the diagonal ablation drops its cross term. The JSON records the full covariance in physical input order, gradient in the same order, signed voltage covariance contribution to variance, independent latent contributions in Ω², and the empirical covariance from all draws. Direct GUM evaluation costs one nominal model evaluation plus algebra; MC and reference count all attempted evaluations including invalid ones. Quadrature node counts appear separately.

## Read the outputs
The valid domain is Vin>Vout. When support crosses the pole, positive-numerator conditional mean and variance diverge; reported quantiles and interval masses then condition on valid inputs, alongside the invalid probability. At exact contact the exponent of the near-zero gap CDF equals the sum of endpoint orders of its active independent errors (1 rectangular, 2 triangular); a moment of order k exists precisely when that exponent exceeds k. This follows by integrating the density against gap to the power −k on a neighborhood of zero. Bounded resistance and positive voltage numerators give the same existence criterion as the reciprocal gap. Undefined reference SD is JSON null. GUM u remains a local linearized diagnostic. 

Endpoint confidence bands are distribution-free order-statistic intervals for the population quantiles under the chosen joint law. Planned-look correction protects both endpoint bands during adaptive stopping within a cell. A cap flag preserves inconclusive endpoint precision. The invalid probability band also corrects across looks within a case. Independent reference confidence bands quantify finite reference probability error, with a correction across all plotted methods and cells. Accuracy under this model does not establish repeated-sampling behavior of real hardware.

Protocol axes use volts for margins and scales. The two marginal voltage error halfwidth components are scale × sqrt(shared_fraction) and scale × sqrt(1−shared_fraction). For the grid's two uniform components this preserves marginal variance while varying covariance. The H2 diagnostic specifically needs the two frozen low-noise cells. The fixed computation assumes ordinary floating-point laboratory values; nearly indistinguishable supply/output voltages, enormous magnitudes or extreme user-defined sample allocations may exceed numerical or memory capacity.

## Joint gain and offset calibration
```sh
python -m bridge_ratio calibration examples/affine-calibration.json --out affine-run
python -m bridge_ratio calibration affine-run/input.json --out affine-replay
python evidence/calibration/run.py
python evidence/calibration/verify_legacy.py
```
The calibration command models readings after a common gain and common additive offset, followed by separate channel noises. For independent X,Y uniformly distributed on [−1,1], fractional gain error G=gX and voltage offset B=b(ρX+√(1−ρ²)Y). For each nominal voltage v, the reading is (1+G)v+B+E. The gain error is dimensionless. In the calibration object, gain_halfwidth is g, offset_scale_V is b in volts, and rho sets the correlation of G and B when both scales are nonzero. At intermediate |ρ| the offset is generally trapezoidal with SD b/√3 and halfwidth b(|ρ|+√(1−ρ²)). Independent reference tolerance and additive reading errors go in errors.rref, errors.vin and errors.vout. Ambiguous errors.shared is rejected in this mode.
 
The denominator support is d±(gd+halfwidth(Ei)+halfwidth(Eo)), d=vin−vout. The output-voltage support is also checked using the physical loadings on X,Y; both lower limits must be positive. A positive denominator within 64 floating-point units of resolution of the voltage scale is rejected because the independent literal-ratio reference cannot resolve it reliably. V1 additive case/study retain their crossing and contact behavior.
 
case.json records the physical covariance in Rref/Vin/Vout order, the gradient, five independent latent variance contributions (Ω²), full and diagonal variances, a high-precision direct physical covariance projection and its naive binary64 diagnostic. The X term excites both gain and offset; X/Y shares describe the specified basis. The derivative with respect to common gain vanishes at the nominal input, while finite gain can still modulate additive errors. A pure common gain therefore gives exactly constant resistance. For a singleton interval, membership uses the analytic atom after separately recording literal numerical roundoff. The calibration command uses fixed sample counts and finite-sample endpoint bands. Each case saves input.json, case.json and a 201-point quantile CSV. See [the recovery protocol](docs/calibration-protocol.md) and [the seven-case results](evidence/calibration/summary.json).
