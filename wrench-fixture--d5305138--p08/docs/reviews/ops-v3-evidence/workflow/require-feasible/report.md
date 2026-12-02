# Four-contact machining fixture — analysis

Design SHA-256: `3dc2874f188ea26ce58d93be1d631fa564fac9dd5bcc6ebedad12cfb308b1bb4`.

N and N*m, about the saved reference origin; positive moment counter-clockwise; normals into object.

| Case | Nominal status | Normal sum N | Wrench alpha | Box rho | Requested box |
|---|---|---:|---:|---:|---|
| drilling | feasible | 98.7037 | 1.70295 | 6.87437 | feasible |
| milling | feasible | 128.002 | 1.32722 | 1.7949 | feasible |
| uplift | feasible | 148.148 | 1.08 | 0.63745 | infeasible_certified |
| overturn | infeasible_certified | — | 0.47947 | — | infeasible_certified |

## Interpretation

Feasible allocations pass independent Cartesian equilibrium, cone, cap, disabled-contact and edge checks. Certified infeasibility requires a separately recomputed positive support-separation gap. Inspect report.json for the complete witness and numerical tolerances.

Unlimited-force closure is separate from finite capacity. Alpha scales the full wrench about zero; rho scales the uncertainty half-widths about the nominal load, allowing a different contact allocation per realization. Neither is hardware certification.

The displayed force slice fixes external Tz and is a sampled feasible inner polygon. Dashed Fx/Fy radii omit torque variation; the complete box is separately checked. Unknown results remain unverified.

Reopen with `python -m wrench_fixture analyze design.resolved.json --out reopened`.
