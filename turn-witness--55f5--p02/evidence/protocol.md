# Protocol fixed before the first experiment

Study date 2026-12-01. Positively oriented ordered triples turn counterclockwise. The target is the exact sign on six finite IEEE 754 binary64 values, after decimal-to-binary conversion. A rational shoelace sum evaluated on independently decoded sign/exponent/fraction bits is the reference. The comparison arms are the ordinary translated float determinant, the exact translated determinant on a common integer lattice, and a conservative first-stage floating error bound with fallback to that same lattice. The benchmark uses Python without native extensions.

## Hypotheses and rejection rules

H1. On the fixed primary corpus below, filtered and always-exact predicates will each have zero sign disagreements with the rational reference. The ordinary determinant will make at least one *finite* sign error on both the near-collinear family and the subnormal family. Any missed clause rejects H1. Separately report nonfinite determinant results as indeterminate.

H2. On ordinary triangles the filter will accept at least 95% of cases and have a smaller median time per triple than always-exact, using the same validated-input entry point and excluding generation and oracle cost. Report the observed ratio even if H2 fails. Median across seven timed passes after one warm pass, alternating or rotating method order between passes. No significance inference from timings.

## Corpus and outputs

Use 512 cases per family and seed 550502. Ordinary triangles have independent coordinates drawn uniformly from [-1,1). Near-collinear examples use integer vectors (n,n+1) and (n+1,n+2) with n in [2^27,2^28), exact area determinant -1 before reversal. Subnormal coordinates are small integer multiples of 2^-1074. Reuse each ordinary triple with powers-of-two scaling by -600, -440, +440, +600. Report fallback reasons, exact sign counts, finite float errors and indeterminate results per family, together with local timing values for all three arms. Include hexadecimal inputs for the first observed disagreement per family to allow direct replay.

Reject NaN and infinity at the input. A plain float intermediate may overflow or underflow even for valid input. Record generator version, seed, case counts, Python/platform and corpus fingerprint. The distributions are constructed stress tests. They do not estimate the incidence of numerical failures in field data.
