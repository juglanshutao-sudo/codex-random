# Iteration notebook

## V0 · strict first-passage spike

Goal: determine whether a box-constrained allocation oracle can certify both attainable endpoints. Implemented an exhaustive integer-grid oracle plus an exact two-cell strict witness. Running `python spike.py` produced 834 closure comparisons with zero disagreements, but requiring a positive terminal cell changed 330 integer-grid ranges. A 0.2 mm bucket concentrated in the first minute would have tipped early. Mixing in 0.1% uniform intensity gives 0.1999 mm in the first minute with a true tip at 120 s. Decision: publish infimum and supremum and export positive mixed histories, with the mixing amount explicit. The early-tip issue is real even with perfect sensors. Remaining work: verify arbitrary bins and multiple intervals, cover partial supports, and compare with independently generated storms.

## V1 · exact audit and controlled storms

Added a fraction-based CLI with clipped support, both point baselines and complete positive-rate witness traces. Added an independent forward simulator and reproducible truth segments, grid results, stress cases and paired whole-storm bootstrap output. The full test suite passed, including exact agreement of the production bounds with the integer oracle and verification of the reconstructed tips for both witnesses. All 21,084 in-model bins were covered; both corrupt records with plausible timestamps silently missed true volume. The low cap rejected the incompatible interval. Intermittent drizzle favored uniform spreading on mean absolute error while looser caps widened the feasible range. See raw logs in evidence/. A supplied rate cap and exact, complete timestamps remain binding external assumptions.

## V2 · distinguish a discrete tip count from physically feasible depth

The sources reviewer found a terminal-count example outside the physical interval. The lead reproduced it and added terminal_within_bounds to bounds-command output while preserving the grid API and experimental series. At 6 mm/h with one 0.2 mm tip in 120 seconds, results/terminal-boundary.csv flags the final 10-second count as outside its identified depth of 1/60 mm. The seven existing regression tests still pass. Endpoint attainability remains separate from closure membership.

## V3 · distinguish a sharp bound from an attainable rainfall history

The project now tests first-passage attainability for each marginal endpoint, and can return a truly extremal piecewise-constant history where it exists. Otherwise it returns the earlier controllable epsilon approximation. Samples cover a first half, last half, interval straddling two tips and the whole record. The independent forward simulator re-emits all tip times for every generated test trace; the exact-or-near witness is saved alongside the updated grid columns. No real-gauge validation was performed.
