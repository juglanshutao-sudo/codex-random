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
