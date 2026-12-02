# Experiment protocol

## Question

When does polygon area fail because vertices were rounded on input, and when does the subsequent evaluation lose area? Signed area is measured in square coordinate units, positive counterclockwise. Two equal Earth-like offsets are a controlled stressor. Coordinates have no geographic projection or ellipsoid.

## Pilot, fixed before execution

Use an exact unit square at offsets 0, 2^30 and 2^54 on both axes. Input area stays 1. Predict raw shoelace loses area at the middle offset, first-vertex translation after conversion recovers 1, and both calculations return 0 after storage at the highest offset. Reject this account if the exact area of the stored middle square differs from 1, or if the stored high-offset square has nonzero area.

## Main study, fixed before the main sweep

* Generate eight fixed seeds per family: rectangle, notched parcel, and long nearly parallel sides. Use the same shape at each offset, both windings and every method. Seeds 0–7 are deterministic design points. Windings of a ring are paired checks, not independent trials.
* Use equal x/y offsets of zero and 2^12, 2^24, 2^28, 2^32, 2^36, 2^40, 2^44, 2^48, 2^52, 2^56. These sampled positions bound a transition; failure can disappear at a later offset.
* Compare left-to-right unshifted shoelace, compensated sum of the same rounded shoelace terms, translated shoelace with both sequential and accurate sums, a JTS-inspired anchored neighboring-edge sum, and exact reference subtraction before float conversion. The last method requires original coordinates. Record its area-of-storage oracle in the local input frame.
* Compute original signed area in rational arithmetic. Reconstruct binary64 vertices as exact rationals, then compute a separately formulated signed area. For each method report exact signed input drift, arithmetic drift, and total drift and verify the first two add to the third. Count a failure when absolute drift is at least 1% of the absolute original area. Both failure types use the same denominator. Check signs separately, including zero.
* H1: On offsets 2^28 through 2^40, translating stored vertices before evaluation will lower the pooled count of arithmetic failures versus raw shoelace by at least half, with at least one raw failure. Falsified otherwise.
* H2: At offsets 2^52 and 2^56, subtracting the exact reference before float conversion will lower the total failure count versus translating stored coordinates by at least half, with at least one late-translation failure. Falsified otherwise.
* Technical checks: known analytic areas and winding reversals, repeated closing vertex, exact decomposition on every exported row, reproducible bytes for the same configuration. Report any divergent cases. Families are constructed simple rings before storage. Counts describe this designed grid; no population inference or timing claim.
