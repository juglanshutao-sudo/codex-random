# Thermal Ledger

**Batch 20261201-e903cee0 · P02 · research brief**

When a sharp conductivity jump lies inside a finite-volume cell, how much steady flux error comes from sampling the material at its center? Can an energy ledger distinguish a physically right face flux from an equally conservative wrong one? This is a verification study for computational heat-transfer practitioners working on one-dimensional layered solids.

The specimen is a unit-length slab under a unit imposed temperature drop and perfect thermal contact. Both boundary temperatures are fixed. Conductivity is positive and piecewise constant, the cross section is one, and volumetric heat capacity can jump independently of conductivity. The steady continuum flux is the reciprocal of the sum of the two layer resistances. Compare center-tagged harmonic and arithmetic conductivities on a uniform mesh to a third scheme that integrates the actual lengths in each material between neighboring temperature points. Predicting conductivity from geometry is outside scope. Geometry must be supplied to the third scheme.

## Sources and remaining questions

- MOOSE's discontinuous-coefficient examples document first-order arithmetic interpolation and higher accuracy for harmonic interpolation on fitted meshes. We borrow the two face closures and add a controlled offset of the interface relative to the mesh. [MOOSE FVDiffusion](https://mooseframework.inl.gov/moose/source/fvkernels/FVDiffusion.html)
- DuMuX derives the two-point transmissibility by enforcing a common face flux and combining the one-sided resistances. Its orthogonality condition motivates the present one-dimensional scope. Center-to-face distances alone leave open what happens if material changes partway through that distance. [DuMuX TPFA derivation](https://dumux.org/docs/doxygen/master/group___c_c_tpfa_discretization.html)
- Kadioglu, Nourgaliev and Mousseau (2008) found coarse-grid rankings can depend on physical assumptions, including for nonlinear fronts. Here the coefficient is independent of temperature and the interface is stationary. We seek ranking reversals attributable to subcell geometry alone. [INL/EXT-08-13999, sections 4–6](https://doi.org/10.2172/928087)

## Limited feasibility calculation

With two equal cells, left conductivity 1, right conductivity 4 and interface at 1/2, combining physical layer resistances gives flux 1.6. Replacing the mixed center-to-center path by arithmetic conductivity 2.5 gives 1.9512195122. Command: `python3 -c "print(1/(.5+.5/4),1/(.25+.5/2.5+.25/4))"`. This small check informed the design and is excluded from the sweep.

## Preregistered tests

1. For 8, 16, 32, 64 and 128 cells, conductivity ratios 1, 4, 16 and 64 (right over left), and fixed interfaces at 1/2, 3/8, 13/32 and 7/15, compare boundary flux and center temperatures to the continuum closed form. Geometry-aware flux relative error must stay below 1e-9 throughout. Harmonic must meet the same bound where the interface lies on a face.
2. For ratio 16 at the fixed aligned interface 1/2, the arithmetic flux error must decrease with each refinement and its 64-to-128 observed order must lie between 0.9 and 1.1. A fixed physical interface and changing subcell phase can give irregular apparent orders. In a separate phase sweep at N=16, k ratio 16 and interface 1/2 + p/N with p = -0.49, -0.375, -0.25, -0.125, 0, 0.125, 0.25, 0.375, 0.49, at least one off-grid case must give lower absolute flux error with arithmetic. Keep all cases.
3. Advance sensible enthalpy (capacity times temperature) with backward Euler over 20 equal time steps of 0.005 from a cold slab. For N=32 and ratio 16, two locations (1/2, 7/15), left/right volumetric capacities 1 and 3, all three methods must keep the cumulative absolute energy balance defect below 1e-9 in unit-area energy and keep temperatures in [0,1] to 1e-12. Store each step's fluxes, heat content and defect. This test checks conservation, separately from accuracy.

Report numerical failures rather than adjusting these thresholds after inspection. The experiment uses deterministic grids and no statistical population.
