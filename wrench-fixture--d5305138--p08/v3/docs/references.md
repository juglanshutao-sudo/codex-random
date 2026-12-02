# V3 actual primary-source reading

Read by /root/p08 on 2026-12-02 during this V3 implementation. URLs below were actually opened; the records distinguish documentation from software execution. No external source code, figures or pages are copied into the project. Citations are short paraphrases; source copyrights remain with their authors.

| Primary source | Actual reading scope | Consequence for this implementation |
|---|---|---|
| [Lynch/Park, Modern Robotics 12.2.3](https://modernrobotics.northwestern.edu/nu-gm-book-resource/12-2-3-force-closure/) | Relevant full transcript: positive wrench span, full-rank/positive-null characterization, squeezing-force caveat, planar/spatial distinctions | Retain separate unlimited-normal closure and bounded-contact questions; an accurate slice does not imply arbitrary-load closure or adequate actuators. |
| [Drake StaticFrictionConeConstraint](https://drake.mit.edu/doxygen_cxx/classdrake_1_1multibody_1_1_static_friction_cone_constraint.html) | Class description and formula, unit-normal condition, constraint/evaluator and contact-force scope | Preserve Coulomb cone semantics and disclose floating normalization; point-contact moment comes from its arm, not an independent torque actuator. |
| [GraspIt! Grasp Quality](https://graspit-simulator.github.io/build/html/grasp_quality.html) | Entire short chapter: GWS construction, projections, normalized contact-force assumption, actual actuation limitation | Keep fixed-torque slices and actual finite caps explicit. Avoid one unexplained scalar quality score. |
| [Boyd/Vandenberghe, revised Convex Optimization slides](https://web.stanford.edu/~boyd/cvxbook/bv_cvxslides.pdf) | PDF pages 42–43 (1-based): separation/supporting hyperplanes; pages 156–160: Lagrangian, dual function, lower-bound proof and LP; pages 164–169: duality and LP examples | Supporting half-planes give outer sets; a candidate multiplier needs a valid bound argument. Our bounded-triangle upper formula is derived directly in design.md and checked rationally. The exact scalar-face reconstruction is an application of these existing ideas, not claimed novelty. |
| [Python 3.12 fractions](https://docs.python.org/3.12/library/fractions.html) | Constructor, exact value of float conversion, numerator/denominator, from_float and limit_denominator distinction | Use exact binary64 rational interpretation; do not silently replace stored floats with nearby decimal/rational values. Serialized numerator/denominator strings are authoritative. |
| [SciPy HiGHS linprog](https://docs.scipy.org/doc/scipy/reference/optimize.linprog-highs.html) | Variable bounds, status codes, equality/inequality residuals and marginal definitions | Numeric equality multiplier supplies search order; raw residuals remain evidence. HiGHS success is not the proof. Online manual was v1.18.0; actual runtime is v1.17.0. |

The book PDF URLs at both web.stanford.edu and www.stanford.edu failed to open with the web retrieval tool. The accessible primary lecture PDF was used instead. This record does not claim reading the unavailable book, all 402 slide pages, Drake/GraspIt! source, or installing/running either simulator.

## Evidence of demand, and the inference made

The original three official sources describe teaching and engineering workflows around wrench spaces, contact constraints, visualization and the gap between normalized force and actual actuation. That is evidence of a real analytical task. The choice to add replayable approximation bounds is our engineering inference from V1's explicitly missing error guarantee. No customer interview, market demand or performance advantage over those systems was established.

## Proof provenance and scope

The bound U(q)=q*b+sum(max_j(a_ij-q*m_ij)) follows by substituting the single moment equality and independently maximizing each bounded triangle. Exact primal attainment proves the chosen support value without trusting floating dual feasibility. The polygon distance argument follows from convexity of distance to a convex set and from P subset K subset Q. Full project-specific derivations and endpoint handling are written in design.md; all arithmetic witnesses are replayed independently.

These sources motivate ordinary established mathematics. The strict result is for the explicitly saved rational generator model. It does not enclose sensor/geometry/material errors, irrational ideal-unit normalization, or true hardware behavior. Our normal norm-squared deviation disclosure is not an interval analysis of physical uncertainty.

## Version 1.1.1 repair reading — P08-OPS-V3-001

Actually opened on 2026-12-02 after the independent underflow finding:

| Primary source | Read scope | Application |
|---|---|---|
| [Python 3.12 math](https://docs.python.org/3.12/library/math.html) | isqrt exact floor/ceiling contract, ldexp, nextafter, finite values | Compute the upward root through an exact scaled integer significand; never first round the rational square to binary64. |
| [Python 3.12 floating-point tutorial](https://docs.python.org/3.12/tutorial/floatingpoint.html) | Binary fraction representation, 53-bit precision, as_integer_ratio and hex | Explain the represented-model boundary and independently compare returned/predecessor squares. |
| [Python 3.12 struct](https://docs.python.org/3.12/library/struct.html) | Standard byte-order prefix, Q and d formats, IEEE binary64 representation | Generate adjacent float pairs across the full finite range for independent tests; not used by the production root algorithm. |

The author-derived scaling/tightness proof and actual red/green evidence are in [ops-v3-001.md](ops-v3-001.md). This reading does not imply an independent reviewer has accepted or closed the repair.
