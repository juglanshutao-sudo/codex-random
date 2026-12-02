# Single-contact diagnostic — analysis

Design SHA-256: `e2d4e0d3891e878d42515a4d9b168eced7f66a8965cc161813a8d1e4f8adf159`.

N and N*m, about the saved reference origin; positive moment counter-clockwise; normals into object.

| Case | Nominal status | Normal sum N | Wrench alpha | Box rho | Requested box |
|---|---|---:|---:|---:|---|
| boundary | feasible | 40 | 2.5 | — | feasible |
| friction_failure | infeasible_certified | — | 0 | — | infeasible_certified |
| moment_failure | infeasible_certified | — | 0 | — | infeasible_certified |

## Interpretation

Feasible allocations pass independent Cartesian equilibrium, cone, cap, disabled-contact and edge checks. Certified infeasibility requires a separately recomputed positive support-separation gap. Inspect report.json for the complete witness and numerical tolerances.

Unlimited-force closure is separate from finite capacity. Alpha scales the full wrench about zero; rho scales the uncertainty half-widths about the nominal load, allowing a different contact allocation per realization. Neither is hardware certification.

The displayed force slice fixes external Tz and is a sampled feasible inner polygon. Dashed Fx/Fy radii omit torque variation; the complete box is separately checked. Unknown results remain unverified.

Reopen with `python -m wrench_fixture analyze design.resolved.json --out reopened`.
