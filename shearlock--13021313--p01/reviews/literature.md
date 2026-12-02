# P01 independent prior-work and claim review

Reviewer /root/p05 · 2026-12-01 · reviewed snapshot f9e01e4f from an isolated git archive, including beam.py, checks.py, protocol, README, published CSV and references.

MOOSE's section on strain increments identifies spurious shear from independent linear rotation interpolation and cites the mean-rotation remedy. The reference deals with three-dimensional beam kinematics and finite-rotation options. Here the average of a linear rotation over a straight element equals its midpoint value. That correspondence supports the proposed comparison within the planar linear subset. [MOOSE beam documentation](https://mooseframework.inl.gov/modules/solid_mechanics/C0TimoshenkoBeam.html)

I also consulted TU Delft's two-node cantilever derivation. For one element of length L, the retained shear term has displacement stiffness S/L and coupling magnitude S/2. The tip rotation stiffness is B/L + SL/3 with full integration, or B/L + SL/4 at midpoint. Eliminating rotation gives the independent compliance L/S + L³/(4(B + SL²/12)) for full integration and L/S + L³/(4B) for midpoint. As thickness decreases the midpoint ratio thus approaches 3/4, while the fully integrated ratio tends to zero. The sign convention used for rotations cancels in the condensation. [TU Delft Timoshenko Beam](https://interactivetextbooks.citg.tudelft.nl/computational-modelling/structural_linear/timoshenko_md.html)

I ran the snapshot's three checks and compared solve_case for N=1, aspect ratios 1, 10, 100 and 1000 with the condensed analytic values. Maximum relative discrepancy across the eight cases was 3.85e-11, arising in the 1000:1 midpoint case. The extra 1000:1 check lies beyond the registered sweep and does not enlarge its conclusions.

Disposition: supported for the registered linear static 1-D model. This is a reproducible numerical demonstration of a known mechanism. Using the two-node Delft formula as a named independent oracle would provide a more directly comparable point than the three-node curved Kratos element. Report derivative trends separately from any claimed physical validation. No blocking prior-work defect.
