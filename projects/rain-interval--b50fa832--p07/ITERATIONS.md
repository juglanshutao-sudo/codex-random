# Iteration notebook

## V0 · strict first-passage spike

Goal: determine whether a box-constrained allocation oracle can certify both attainable endpoints. Implemented an exhaustive integer-grid oracle plus an exact two-cell strict witness. Running `python spike.py` produced 834 closure comparisons with zero disagreements, but requiring a positive terminal cell changed 330 integer-grid ranges. A 0.2 mm bucket concentrated in the first minute would have tipped early. Mixing in 0.1% uniform intensity gives 0.1999 mm in the first minute with a true tip at 120 s. Decision: publish infimum and supremum and export positive mixed histories, with the mixing amount explicit. The early-tip issue is real even with perfect sensors. Remaining work: verify arbitrary bins and multiple intervals, cover partial supports, and compare with independently generated storms.

## V1 · exact audit and controlled storms

Added a fraction-based CLI with clipped support, both point baselines and complete positive-rate witness traces. Added an independent forward simulator and reproducible truth segments, grid results, stress cases and paired whole-storm bootstrap output. The full test suite passed, including exact agreement of the production bounds with the integer oracle and verification of the reconstructed tips for both witnesses. All 21,084 in-model bins were covered; both corrupt records with plausible timestamps silently missed true volume. The low cap rejected the incompatible interval. Intermittent drizzle favored uniform spreading on mean absolute error while looser caps widened the feasible range. See raw logs in evidence/. A supplied rate cap and exact, complete timestamps remain binding external assumptions.
