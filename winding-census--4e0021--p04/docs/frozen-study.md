# Experiment fixed before the V0 probe

Recorded 2026-12-01 UTC by /root/winding for 20261201-heliograph-4e0021-P04. Audience: vector artists and graphics engineers deciding what happens if a contour reverses. Inputs are closed directed polygonal walks in a Cartesian y-up plane. Connect the last point to the first. Repeated points, partial retraces, overlapping contours and proper crossings are allowed. Endpoints are rational. Every area is in squared coordinate units. The unbounded exterior has winding zero and is outside the reported histogram.

## Predictions and thresholds

1. For concentric axis-aligned squares of side 4 and 2, same-direction contours have a nonzero-minus-evenodd area of exactly 4; reversing only the inner contour reduces it to 0. Reject on any discrepancy.
2. For every registered case below, reversing every contour maps each nonzero area class k to −k and preserves each filled area exactly. Reject on one failed equality. The known geometric identity is a check of the implementation.
3. In the 48 generated cases, doubling both dimensions of a deterministic point grid from 6 to 12 will never increase absolute error in the estimated area of disagreement. Reject on one increase. Report improved, tied and worsened counts, and the largest deterioration, with its raw path. This comparison is empirical and scoped to these cases. Grid accuracy measures absolute area error divided by axis-aligned bounding-box area.

## Fixed comparisons

- Two nested squares in both orientation configurations, a same-direction double circuit, a rational-crossing bow tie, disjoint squares, edge-touching squares, a contour with an out-and-back spur and a five-tip star. The bow tie (0,0),(3,2),(0,2),(2,0) has intersection (6/5,4/5), negative lobe area 4/5 and positive lobe area 9/5. Each lobe has |w|=1. Self-intersection alone cannot guarantee disagreement.
- For each of three ordered families (one 6-vertex walk, one 9-vertex walk, two 5-vertex walks), generate 16 cases in order. A single Python random.Random(41004) stream draws integer x then y with randint(-6,6). Keep generated order, repeats, all orientations and ties. Store inputs and outcomes. This ensemble is a geometric stress test and has no population interpretation.
- Ground truth integrates linear edge separations within y-slabs split at all vertex and crossing heights, using rational arithmetic. Each bounded band gets a rational interior witness. Check it with an independent upward-ray, half-open edge intersection classifier and check the integral of signed winding against the sum of directed shoelace areas. Any exact disagreement fails verification, independent of H1–H3.
- Approximation baseline classifies one point at offsets (11/29,17/31) within every grid cell of the input bounding box. A point on a contour contributes zero to the disagreement estimate, since the two SVG fills include the outline. Report boundary hits. Use the same probe and input box at both resolutions. No tuning, no hidden exclusions, no statistical significance tests.
- V0 isolates the bow tie and a coincident double circuit. V1 adds complete inputs, reversal, a point oracle, raw study outputs, the registered comparison, test fixtures and replay. A further independently constructed area comparison on arbitrary oblique paths would strengthen the classification-based checks.
