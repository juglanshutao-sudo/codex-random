# Particle Order independent methods review · V1

**Verdict — findings to resolve.** The registered fixture and sequential results reproduce, including the inconclusive primary contrast. A representable, valid uniform variate breaks exact equal-weight stratification in both the stratified and systematic resamplers.

**Scope.** Reviewer beta, /root/audit_beta, 2026-12-01. Archived particle-order--fadabdc2--p04 from 7465b56316a845999e44e7f8dba479956fc7babb on Linux x86_64, CPython 3.12.14, NumPy 2.3.5. Read charter, preregistration, methods, config, algorithms, test and evidence audit. No project changes. resampling.py SHA-256 137e2c95efe9aea1108f66e498709c38e45ca721c147cfe8082ab2ed88aa3c4f.

## Reproduction and estimands

From the project directory, I ran the following commands, all exit 0. REVIEW points to this report's sibling folder P04-beta.

```sh
python3 -B spike.py
python3 -B experiment.py --out ../p04-export
python3 -B verify.py
python3 -B "$REVIEW/p04-check.py" .
```

Four acceptance tests passed, including deterministic full numerical replay, stored raw fixture checks, direct dense Gaussian posterior audit on one path per regime, and path-cluster bootstrap reconstruction. I inspected the 55,296 single-cloud outcomes' schema, replication, analytic comparison and the outcome table. The marginal cool mass is 1/4. The warm-cool difference is 4°C, giving multinomial MSE 3/N. Half the strata have one cool and one warm half, independent stratum variances give 2/N, and one shared offset gives error ±1°C under alternating order. Sorting aligns the 1/4 boundary for all three specified sizes. The spike returned alternating means of 21 and 23, and sorted means of 22 and 22.

My independent script computed the scalar Gaussian update in information form on every path and time, checking all 6,912 posterior means and variances and the observation-gap mask. Maximum discrepancy was 1.43e−14. I read all 82,944 posterior particle estimates. In all 288 regime/budget/path cells, six estimates agreed exactly before the first resampling step. I recomputed the primary path MSEs and paired bootstrap endpoints from raw time steps, obtaining −0.00172753994644 °C², interval [−0.00406359819561,+0.00050877610656]. Using the same truth, observations, initial cloud, child-slot propagation and uniforms within a path/budget is a fair coupled comparison. Sampling whole paths preserves serial correlation. Different orderings change coupling after the first draw, including for the permutation-invariant multinomial marginal. Conditioning error and latent tracking error are distinct estimands. Three synthetic regimes and one fixed shuffle per N bound the conclusion. Raw SHA-256 for estimates.csv.gz is 749d1b635551f64db6a75826bbcccfe9c5711fd5ffe648cdb49a8a33fef9c447 and for contrasts.csv is fc2939ede3c3e38b6d2490c112abac029f231e7953779c19fa43d09c8af3b3b8.

## Core finding

**Medium, numerical boundary contract.** Call ancestor_indices with four equal positive weights, each uniform set to np.nextafter(1.0,0.0), and either method “stratified” or “systematic”. Both return [0,2,3,3]. The exact point (i+u)/4 is in [i/4,(i+1)/4), so all four intervals must contribute one ancestor each, [0,1,2,3]. The current implementation clamps only the final normalized point. Interior arithmetic can round up onto the next stratum's boundary, causing searchsorted(side='right') to select the wrong parent. The same problem occurs at the registered sizes 16 and 64. This endpoint occurs with extremely small probability for the frozen RNG stream, and I found no evidence that it changes the registered comparison. Retain half-open interval semantics for each stratum, test shared and independent offsets near their upper endpoints, and recheck the equal-weight and zero-weight cases. P04 owner to return the trigger for independent recheck.

## Primary-source checks

Douc, Cappé and Moulines' ordering-dependent systematic example underlies the single-cloud experiment. Gerber, Chopin and Whiteley distinguish ordering and dependence effects in resampling, which the project tests at finite N. Kalman's filtering construction provides the scalar Gaussian reference for the longitudinal design. These are mathematical and source comparisons. [Douc et al.](https://arxiv.org/html/cs/0507025v1) · [Gerber et al.](https://arxiv.org/abs/1707.01845) · [Kalman, original article in a university-hosted copy](https://cs-www.cs.yale.edu/homes/yry/readings/general/Kalman1960.pdf)
