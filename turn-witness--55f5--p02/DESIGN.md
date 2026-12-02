# An orientation experiment for geometry developers

A triangle with integer vertices can have a determinant of exactly one while both rounded products in its floating-point determinant are identical. TurnWitness lets someone supplying a triple distinguish cancellation from a truly collinear input and reproduce that distinction from the six stored numbers. The experiment asks how often a conservative filter can avoid arbitrary-precision arithmetic and where its running-time advantage disappears. It applies to finite binary64 coordinates in a Cartesian plane with upward-pointing y.

## Three comparison projects

These observations come from the linked author documentation, inspected 2026-12-01. Timing comparisons in this repository concern its Python implementations only.

| Reference | Capability serving as a standard | Choice and gap here |
| --- | --- | --- |
| [Jonathan Shewchuk, robust geometric predicates](https://www.cs.cmu.edu/~quake/robust.html) | Adaptive evaluation spends additional precision near degeneracy. The author distinguishes 2D/3D orientation and in-circle predicates. | Measure the frequency and cost of the fast decision. The fallback is an exact integer determinant. A compiled expansion-arithmetic kernel and higher-dimensional predicates lie outside this study. |
| [CGAL exact predicates kernel](https://doc.cgal.org/latest/Kernel_23/classCGAL_1_1Exact__predicates__inexact__constructions__kernel.html) | A clearly specified exact predicate on Cartesian doubles can coexist with inexact constructions. | Define what a sign means for already-rounded coordinates. This study handles one predicate and includes no polygon constructions or tolerance model for measurements. |
| [Mourner, robust-predicates](https://github.com/mourner/robust-predicates) | Provides both ordinary and robust entry points and explicitly calls out screen-space y direction. | A single replayable triple exposes both results using Cartesian y-up. Returning a sign and a decision path makes each discrepancy inspectable. No signed-area estimate is promised. |

The exact integer implementation lifts all six values to a common power-of-two denominator. The independent oracle decodes IEEE bit fields, then evaluates the unshifted shoelace sum with rational arithmetic. Both compute the same mathematical predicate using different representations and evaluation order. Python documents exact ratio and hexadecimal representations of a float. [Python float methods](https://docs.python.org/3/library/stdtypes.html#float.as_integer_ratio)

## Error filter

With unit roundoff u = 2^-53, let p and q be the two rounded products built from rounded differences after translating the origin to A. For each nonzero difference we admit magnitudes only within [2^-450, 2^450]. Exact zero differences are safe for finite inputs in gradual-underflow binary64. In the admitted range all nonzero products and their threshold are normal. Each product incorporates at most three roundings. Its deviation from the exact product is bounded by ((1-u)^-3 - 1) times the magnitude of the rounded product, less than 4u times that magnitude. A rounded subtraction introduces at most u times the magnitude of its exact input in the normal range. A nonzero cancellation result remains normal: the smallest nonzero product has a representable spacing of at least 2^-952. Thus the sign is certified if the absolute rounded determinant exceeds 8u times the rounded sum of the two product magnitudes. This wider margin absorbs rounding in the sum. A zero determinant, insufficient margin or out-of-range difference takes the integer fallback. The core assumes standard nearest-even binary64 arithmetic, gradual underflow and separate operations.

## Deliverable and acceptance

The P02 owner supplies a standard-library Python CLI, importable predicate, rational differential oracle, seeded experiment runner, replay inputs, tests and measured stage records. The primary criteria and corpus are fixed in [the preregistered protocol](evidence/protocol.md). The CLI must also distinguish nonfinite intermediate results from finite zero and reject nonfinite user coordinates. The main uncertainty is the performance of the guarded fast path in Python compared with always lifting to integers, especially under exponent extremes.

## Certified normalization

The public default `normalized` first uses the V1 guard. When that guard rejects a range, take the exponent eᵢ from `frexp` of each nonzero original coordinate and let h be their maximum. If max(eᵢ) − min(eᵢ) ≤ 395, multiply *original coordinates* by 2⁻ʰ using `ldexp` and retry the V1 filter. The range rejection implies at least one nonzero coordinate. All nonzero scaled values have magnitude at least 2⁻³⁹⁶ and less than 1. The scale changes only the exponent of an exactly represented significand, including for initially subnormal values. The mapping is exact and reversible, and the determinant changes by the positive factor 2⁻²ʰ. The minimum nonzero coordinate spacing after scaling is at least 2⁻⁴⁴⁸, so each nonzero difference passes the existing lower guard, and the upper bound for magnitudes of differences is 2. If cancellation still occurs, the integer determinant on these exactly scaled inputs has the original sign. Wider exponent spreads use the integer result on the original values. No determinant magnitude is reconstructed in binary64.

For example, scaling (0,0), (2¹⁰²³,0), (2¹⁰²³,2⁻¹⁰⁷⁴) down by 2¹⁰²⁴ in binary64 would collapse the last two vertices. The spread guard preserves +1 through the original integer fallback. The earlier filtered method stays available through `method="filtered"` as the experimental control.
