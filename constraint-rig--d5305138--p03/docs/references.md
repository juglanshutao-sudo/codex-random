# Primary references and attribution

- LAMMPS authors, [fix shake/rattle, syntax and description](https://docs.lammps.org/fix_shake.html). Read tolerance, iteration budget, squared distance and orthogonality, and the two corrections in velocity Verlet. The documented application is molecular dynamics. We use a pinned planar four-bar and do not run LAMMPS.
- GROMACS development team, [Constraint algorithms, SHAKE and LINCS formulas](https://manual.gromacs.org/documentation/2025-current/reference-manual/algorithms/constraint-algorithms.html). Read equations 100–108, gradient–mass coupling, and velocity half-step projection. We use dense Newton on three constraints and compare against projected RK4; LINCS performance is outside this experiment.
- SUNDIALS team, [IDA mathematical considerations, sections 5.2.1–5.2.2](https://sundials.readthedocs.io/en/latest/ida/Mathematics_link.html). Read requirements on consistent initial data and the stated index-one scope of the automatic initializer. We compute positions and velocities geometrically and validate against a reduced ODE. We did not run IDA on this index-three formulation.

These manuals are attributed technical references only. No upstream source code, illustrations or manual text are redistributed. Implementations and plots here are original.

- Haruo Yoshida, “Construction of higher order symplectic integrators” (1990), [doi:10.1016/0375-9601(90)90092-3](https://doi.org/10.1016/0375-9601(90)90092-3). Read §3–4, especially equations 3.3–4.6 and the signed cubic-cancellation conditions. Our application to the constrained map and explicit physical-time clock is explained in protocol-v3.md. This study uses the algebraic coefficients, with original implementation; no paper figures, program, or substantial text copied.
