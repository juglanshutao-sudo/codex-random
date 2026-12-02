# Pre-analysis record · 20261201-a9e47c31-P03

Written December 1, 2026 UTC before running any Veil Survey experiment. This reproducible methods study assesses finite-sample risk at equal **nominal** binary-channel privacy loss. The reader can reproduce a risk table or inspect every possible response count for one hypothetical study. No participants or real survey responses are used.

## Inputs and channels

Take independent Bernoulli(p) statuses, one response per person, independent device and compliance coins across people. Let b=P(yes|0), a=P(yes|1), d=a−b. The symmetric Warner baseline has (b,a)=(1,R)/(R+1). Two prespecified asymmetric forced-response arms have (b,a)=(b_W/2,a_W/2) and (1−a_W/2,1−b_W/2). Call them low-yes and high-yes. These are legitimate forced designs: force yes with probability b, force no with 1−a, otherwise tell the truth. R is max(a/b,(1−b)/(1−a)) for monotone channels; verify it exactly for every arm. Epsilon equals ln(R). Asymmetric arms saturate different output constraints. Equal worst-case privacy need not imply equal output distributions.

Independently with probability c, a participant ignores their instruction and always reports no. For c>0 the assigned channel is nominal; show both nominal and effective ratios. Assume the analyst uses the assigned compliant inverse in all cases. Then Y is binomial(n, (1−c)(b+dp)); the raw estimate is (Y/n−b)/d and clipping projects it to [0,1]. Bias is E[estimate]−p, clipping-induced bias is E[clipped−raw], MSE is E[(estimate−p)^2]. Do not condition on outcomes inside the parameter range.

## Fixed design and decision rules

Enumerate the full Cartesian product of R in {2,3,5}, n in {1,4,16,64}, p in {0,1/20,1/5,1/2,4/5,19/20,1}, c in {0,1/10,1/4}, and the three arms. Weight all count outcomes by their exact binomial probability. Record every risk row as well as a rerunnable per-count witness. No random seeds, simulation or interpolation. Do not change this grid after reading the results.

- H1. Under compliance Warner has strictly smaller raw MSE than either asymmetric arm for every paired setting. An equality or reversal refutes this assertion.
- H2. Clipping weakly reduces MSE for each arm in each setting, but the clipped estimator of an asymmetric arm beats clipped Warner at some compliant interior p. Absence of an interior witness or any within-arm MSE increase falsifies the respective claim. Report ranking ties and both directions, including n≥4 examples if present.
- H3. For c>0 always-no responses induce negative raw bias in every arm, equal for Warner and low-yes and more negative for high-yes. At least one compliant interior setting has nonzero clipping-induced bias. Check each condition using exact arithmetic.

The two technical risks are matching both output likelihood-ratio constraints and resolving very small risk differences without numerical cancellation. Accept the run only with moment identities, exact total binomial mass, correct boundary handling and independent brute-force Bernoulli-sequence agreement on small samples. Claim a finite-grid finding where no proof is given. With one total count and unknown c the model has one response probability and two unknowns; this is a sensitivity analysis.
