# Iteration evidence

## V0 · Distinguish a normal offset from radial subtraction

Goal. Falsify the envelope construction and the sign convention before producing a profile. Implemented the analytic Cartesian left-normal offset and the local derivative factor. A separate periodic polar fixture differentiates pitch coordinates by centred differences. A synthetic jet sets curvature to precisely the reciprocal of the roller radius.

Check with `python3 -B tests/v0_probe.py`. Across 361 points, maximum normal-to-tangent residual was 9.93e-11 mm and maximum distance error 9.77e-15 mm. The deliberately radial comparator reached 0.69766 mm of tangential error. The cusp fixture returned exactly zero offset factor. The protocol for the later peak-angle experiment was frozen before running it. Neither fixture evaluates global interference. [Raw](../evidence/v0.json)

## V1 · Work from a motion table to a closed outline and reusable audit

Implemented four analytic stroke laws and dwell, finite one-sided derivatives, two original full-cycle designs, local geometry and threshold flags, physical-scale SVG, reusable CSV and JSON. Added the registered 36-cell experiment and its reference search, complete measurements and plot.

Run both README design commands and `python3 -B -m unittest discover -s tests -v`. The default transfer design yielded 0 flagged pressure or offset rows. At 0.5° the intentionally short rise yielded 105 over-limit rows, 10 local-offset risk rows and a minimum factor of −2.24558 on the left of the 25° join. Ten tests passed, including XML/CSV independent re-import. The 144 study estimates supported each frozen hypothesis in its specified domain. Ten of the 24 higher-lift cases remained below the H1 per-case threshold. [Test log](../evidence/v1-tests.txt) · [Nominal report](../evidence/index-wheel-report.json) · [Risk report](../evidence/short-stroke-report.json)

Open limits at this stage include sampling between grid points, global geometric collisions, other follower arrangements, dynamics and out-of-sample generalization. A separate reviewer can reproduce and challenge these results.
