# P01 independent methods and implementation review

**Approved for the registered simulation claim.** Reviewer `/root/method` had no implementation role. The immutable commit reviewed was `7908993f516569728601acf819a6b6806ee8e62b`. I extracted the project into private scratch and ran CPython 3.12.14 with NumPy 2.3.5 and SciPy 1.17.0.

## Replay and independent checks

- Read the protocol, derivation, cited-work comparisons, implementation record, raw data, solver, acquisition and uncertainty code. I ran `python -B -m unittest -q` (12 passed), `python -B arc_design.py sweep --out independent-run`, `python -B evidence/v0_probe.py`, and `python -B design_information.py compare independent-run/pairs.csv`. The two registered CSVs, V0 JSON and local-information JSON matched their checked-in equivalents byte for byte.
- Independently reconstructed the losses from all 9,216 fitted radii. For the 60° ideal cell the means were 0.01577688 (uniform) and 0.01022844 (three sites). The whole-part contrast mean was −0.00318191. The registered percentile interval was [−0.00385225, −0.00252583]. A separate normal approximation using the paired raw contrast gave [−0.00384135, −0.00252247]. At 60° the site-offset loss ratio rose to 1.56558.
- Exported trials 0, 13 and 274 through the sample CLI in all nine cells. Refit the 54 point clouds by minimizing all three parameters jointly, using a centroid/mean-distance start, finite-difference derivatives and ordinary radial residuals. The maximum radius discrepancy after division by the true radius was 1.28 × 10⁻⁷, and the largest center displacement was 1.30 × 10⁻⁶ length units.
- An independent three-group calculation uses the site-mean weights (1/2, −cos 30°, 1/2)/(1−cos 30°) with group sizes 8,16,8. It gave relative radius SDs of 0.0123426 with touch noise and 0.0435128 with an equal additional site SD. The code's crossover prediction was site SD/radius 0.00210729.

## Interpretation

Both plans spend 32 touches. The solver sees only observed Cartesian coordinates, uses the same objective and scale normalization, and estimates the center freely. Matching touch draws by index preserves each plan's marginal distribution. Shared endpoint effects and repeated-site offsets are consistent with the acquisition model. Statistical resampling keeps partners together and the single registered contrast determines the claim. The secondary linear calculation propagates shared-site variance into an unweighted geometric fit and compares it with a central empirical width, which can depart from an SD for heavy-tailed radii.

All registered fits returned finite results. The largest observed absolute relative error was 1.9935 despite the 0.25 loss cap. At 30° with site offsets, the cap affected 20 uniform and 87 three-site observations. Finite convergence of a local optimizer and bounded loss provide limited information about extreme geometric error. Instrument calibration, motion cost and general optimality would each require additional evidence. No blocking implementation or scientific finding.
