# Iteration record

## Frozen protocol and V0

The hypotheses in preregistration.md were frozen before the study implementation. Its SHA-256 digest is 4f2550128f74fd90238a6e233fb795459ce3f6c8e0c5488ff13437578cfcb548. Its proposed directory name was superseded by the coordinated registry slug. Numerical choices and hypothesis thresholds remain as registered.

The feasibility question was whether a binary64 point probe could obscure the distinction between attained and limiting coverage. The standalone Bernoulli probe in evidence/probe.py reproduced a Wilson jump from 0.79345068562276255 to 1 over adjacent floating-point probabilities. The Wald examples gave 1, 0 and 1 at p=0, .25 and 1. The output in evidence/v0.txt justified separate closed-point, limit and open-plateau records.

## V1

The finite-count kernel now constructs the three families, inspects pointwise width, computes an infimum over an arbitrary closed domain and exports the full experiment. Regression tests cover the independent Bernoulli cases, Wang's published coefficient, binomial inversion, symmetry, a quadrature length check and nested-domain edge behavior. The evidence replay uses Python's integer binomial coefficients, direct powers and compensated summation with no numerical-library imports. Test and replay outputs are in evidence/verification.txt.

Remaining research opportunity for a deeper iteration is grid phase sensitivity. The registered conclusions concern origin-aligned grids only. A supplementary shift experiment could locate circumstances in which a change in origin materially changes grid optimism at fixed spacing. Independent V2 review and release disposition follow this V1 snapshot.
