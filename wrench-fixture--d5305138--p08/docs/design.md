# Frozen recovery design — V1.0.1

Project `20261202-d5305138-P08`, owner `/root/p08`. This is the same project after the execution environment was replaced. The earlier V1 files were absent at recovery. Version 1.0.1 is a semantic reconstruction, **not a claim of byte-identical restoration**. No old execution log is copied into new evidence. The protocol below is frozen before restoring production code; new evidence is generated in this environment.

## Scope and user route

Mechanical teaching and preliminary fixture analysis: create/open a JSON design, validate explicit units, solve all external wrenches, inspect forces and independent checks, test uncertainty, edit/disable contacts, save/reopen, compare equal scenarios, scan load/friction/caps, export CSV/JSON and SVG/PNG. Fixed contacts, one planar rigid body, static Coulomb friction. This is not hardware certification or a contact/dynamics simulator.

Internal SI: positions m, forces N, moments N*m. Input position supports m/mm and moment independently N*m/N*mm. x right, y up, positive moment counter-clockwise about `reference_origin`; normals point from fixture into object. `t=(-ny,nx)`, exact planar cone edges `d±=n±mu*t`. Each edge coefficient is nonnegative N; their sum is the normal force. Wrench columns are `[dx,dy,rx*dy-ry*dx]`. Minimize the sum of **all** contact normals (including supports), with `W lambda=-external` and pair sums <= caps. No actuator linkage or screw force is inferred.

`model.py` owns strict finite JSON, units, normalized contacts, edits and canonical digest. `solver.py` owns HiGHS LPs and geometric diagnostics. `verify.py` uses standard-library Cartesian arithmetic, not the LP matrix: force sums, cross products, physical cone/cap checks and separating support inequalities. `cli.py` owns complete file workflows. `render.py` produces original static engineering plates via Matplotlib Agg; never browser screenshots.

## Evidence semantics

Solver success alone is insufficient: independent physical checks must pass. Infeasibility is certified only when an independent recomputation establishes `(-external) dot y > sum_i cap_i max(0, edge_i- dot y, edge_i+ dot y)` above the recorded floating-point tolerance. Otherwise report unverified/numerical uncertainty. The covector and every support contribution are exported. This is a numerical certificate, not exact rational arithmetic.

Unlimited-normal force closure is separate from finite capacity. Removing caps is a diagnostic for normal-cap limitation; removing tangential friction restrictions is a diagnostic relaxation for friction limitation, not a prediction of slipping. A remaining failure is geometry or unilateral normal limitation.

Uncertainty is a centered box in `(Fx,Fy,Tz)`, with independent contact allocation for each realization. All distinct vertices are checked; convexity gives containment. A shared rho with per-vertex allocations gives the largest uniform scale of half-widths. Unknown vertex results must remain unknown rather than being called proved infeasible. Load alpha scales the whole wrench about zero. The force slice fixes external moment; V1 joins sampled support maximizers into a feasible **inner** polygon, not a complete-boundary claim.

## Frozen V0 analytic protocol

Two contacts at ±0.05 m on x, inward x normals, mu=0.5, cap 40 N each. Deterministic analytic probes, not hardware experiments:

| Probe | Independently derived expectation |
|---|---|
| External `(0,-20,0)` | Minimum normal sum 40 N, each upward tangent 10 N, alpha 2 |
| External `(0,0,1)` | Left tangent +10 N, right tangent -10 N |
| External `(0,-30,0.8)` | Left tangent 23 N exceeds 20 N cap; infeasible despite total vertical friction capacity 40 N |
| Previous case, caps relaxed | Feasible; force closure remains true |
| Nominal `(0,-20,0)`, half-width `(0,2,0.1)` | rho 5 |
| Zero-moment force slice | Diamond `(±40,0),(0,±40)`, area 3200 N² |
| Unit conversion, frame rotation/origin shift | Same physical optimum |
| Force/witness tampering | Independent checker rejects |

Budget: deterministic core tests and counterexample before workflow integration; preserve actual new failure and pass logs. The red run initially fails for missing implementation, explicitly not a claimed numerical bug. The total-friction heuristic counterexample supplies the semantic falsification. Old numbers are expectations until freshly rerun.

## Visual design decision

Four distinct directions were considered in the original design and retained in recovery: dark instrument dashboard (weak print readability), blue drafting sheet (weak failure color separation), warm engineering folio (selected), monochrome sequential worksheet (slower comparison). The selected direction places one large contact diagram beside a force slice, with a compact allocation strip and model capacity metrics. Colors: warm paper #f5f2eb, ink #142d36, teal #117c79 for contact/feasible states, vermilion #c14f36 for external load/failure, ochre #c8943f for cones. Fonts use DejaVu and detected CJK fallbacks. Dense designs retain full CSV/JSON even when labels are condensed.

## Stages and limits

Recovery V1.0.1 must rerun all workflows, installation and actually open four final renders. V2 remains pending independent review bound to the new immutable source. V3 remains pending: adaptive support-oracle polygon refinement with independently replayable edge error/optimality bounds and design/report binding. No elastic preload, contact formation, pressure/stress, 3D torsion, dynamic slip or hardware validation is promised. Available-contact normals are normalized idempotently so saved oblique designs can reopen without digest drift.
