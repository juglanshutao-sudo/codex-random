# V3 frozen design: auditable adaptive force slices

Project 20261202-d5305138-P08, owner /root/p08. Frozen before V3 production code. User/root explicitly authorizes autonomous design and native implementation, no new subagents or Git operations. Existing V1 source and evidence remain available; new experiment outputs live under v3/. Version target 1.1.0; final state remains implemented_pending_review.

## Intent and alternatives

Replace the absence of a force-slice approximation guarantee with saved, independently replayable inner/outer polygons, a meaningful error target, and honest budget exhaustion. Preserve bounded planar friction/contact semantics and all V1 commands. This is a known convex approximation workflow, not a new algorithm claim.

Considered: (A) residual-inflated floating dual bounds, inexpensive but conditional numerical guarantees; (B) exact rational auditing of bounded contact simplices and scalar moment dual, selected; (C) enumerate the full contact-product polytope, exponential and reserved for an independent small-case oracle. Choice B exploits that this particular projection has only ONE equality constraint, the prescribed moment. It avoids treating the LP solver's optimal flag as a proof.

## Exact represented model and limits

The authoritative certificate model is the canonical design's SI binary64 numbers interpreted exactly as rationals (Fraction.from_float), followed by exact arithmetic for d-=n-mu*t, d+=n+mu*t and r cross d. Stored normals were normalized by the existing loader in floating point. Their tiny normalization/measurement error is not enclosed by this certificate: it certifies the saved GENERATOR model, not ideal real-valued normals or physical hardware. The cap is the sum of the two generator coefficients as in V1. Export the maximum stored normal norm-squared deviation, model contract identifier and canonical design SHA-256. Do not describe this as exact real-world Coulomb/contact prediction.

Each available contact contributes the triangle with vertices (zero, C*d-, C*d+) in force/moment space. Disabled/zero-cap contacts contribute zero. For fixed external tau let b=-tau be contact moment. The product of these triangles is compact and convex. Its moment interval is the exact sum of each triangle's minimum/maximum moments. Outside that interval the slice is exactly empty for this represented model; no LP infeasibility status is needed.

## Support query: numeric candidate, exact reconstruction

For direction u in external-force space, let each contact's triangle vertex j have contact force f_ij, moment m_ij and a_ij=-u dot f_ij. For ANY rational q:

    h_K(u) <= q*b + sum_i max_j(a_ij - q*m_ij) = U(q).

This follows by substituting the moment equality and bounding each independent triangle by its maximum vertex value. No dual residual or solver success assumption appears in the inequality.

One scaled HiGHS LP per requested direction supplies a useful approximate scalar equality multiplier. Candidate exact q values are zero and the finite breakpoints (a_ij-a_ik)/(m_ij-m_ik), omitting zero denominators. Try candidates nearest the numeric multiplier first. At a candidate q, collect every exactly maximizing triangle vertex. If the sum of their minimum moments <= b <= sum of their maximum moments, choose the two corresponding product allocations and interpolate by a rational weight to hit b EXACTLY. Every selected vertex is on the same exposed dual face, so the reconstructed allocation has objective exactly U(q). This is an exact primal/upper-bound equality certificate. Fallback visits the remaining finite breakpoints; it is a specialized scalar-dual reconstruction, not a second hidden floating LP.

Why the finite fallback suffices: U is a convex piecewise-linear function, whose slopes change only at these contact-line crossings. For a feasible moment, a minimizer exists at a crossing or on an adjacent flat interval; a crossing endpoint or q=0 supplies one. At that q, b lies in the sum of maximizing vertices' moment intervals. Endpoint slices and zero moment coefficients are included. This lemma and every returned equality are independently checked; the checker need not rerun the minimization.

Record direction, LP call/status/iterations, raw coefficients and exact residuals, chosen q, exact candidate count, exact allocation, support value and replay evidence. LP failure may trigger exact fallback; a solver warning is retained rather than being disguised. The resulting mathematical certificate does not depend on that LP outcome. Total support-query and LP costs are explicit.

## Inner/outer construction and termination

Start with an exact axis-aligned box from independent triangle force-coordinate extrema. Each certified support point is inside K; their convex hull P is an inner polygon. Every certified inequality u dot x <= h_K(u) clips the outer polygon Q. All clipping/hull predicates use rational arithmetic. Hence P subset K subset Q.

For each vertex v of Q compute its exact squared Euclidean distance to P (point, segment or convex polygon), using rational projection onto edges. Let E2 be the maximum of these values. Distance to a convex set is convex; every point of Q is a convex combination of its vertices. Therefore Hausdorff(K,P)^2 <= E2. Inner/outer shoelace areas provide exact area bounds. Compare E2 with the EXACT square of the specified binary64 tolerance; a display square root is rounded upward and is not the authoritative proof.

The next query points from the closest point of P toward a farthest outer vertex. Seed with cardinal directions, then refine the largest uncovered gap. Repeated directions or exhausted budget must not be called success. Empty slice, target_met, budget_exhausted and stalled are distinct; a valid enclosure can exist without the requested target being established. Budget counts actual support LP queries, 1–128, default 48. Target is an absolute force-space distance in N, default 0.05 N. No relative area-only convergence is allowed for thin sets. A query may be algebraically exact while the polygon remains too coarse.

## Independent replay and binding

New production modules: certified.py (queries/enclosure), replay.py (standard library certificate auditor), adaptive_render.py (printable SVG/PNG). replay.py imports neither solver.py nor certified.py, nor their support/hull helpers. It reconstructs triangle arithmetic from the supplied Design, checks exact primal constraints and the scalar upper-bound equality, then independently reconstructs the half-plane intersection by pairwise boundary intersections. It recomputes inner hull, areas and squared gap; rejects altered design, tau, coefficients, support bounds, polygon vertices, target claims and budgets. Rational fields are canonical strings and parsing has resource limits. Report digest protects accidental corruption, but is not authentication; tests rehash malicious changes to exercise arithmetic checks.

CLI adds refine and replay. refine saves design.resolved.json, certificate.json, replay.json, samples.csv, bounds.csv and printable diagrams. replay takes BOTH a design and certificate and performs no LP solve. Editing gains explicit --position-m and --normal, alongside existing mu/cap/disable, and persists/reopens before analysis. Existing analyze remains the fixed-sampling V1 path for compatibility and honest baseline comparison.

Historical owner/delivery manifests remain historical snapshots; do not feed mutable project.json, owner-report, iterations, reviews, runtime logs or manifest files into a new source digest. New stable source/artifact manifests exclude those mutable records and themselves. Git tree binds all final bytes; only root operates Git.

## Frozen acceptance and study matrix

| Input / adversary | Expected evidence |
|---|---|
| Opposed jaws, tau=0, mu=.5, caps40 | Exact diamond; area3200, query supports/allocations replay; force closure separate |
| Two orthogonal frictionless contacts at origin | Exact rectangular force set; no false closure claim |
| Opposed jaws, nonzero tau | Compare complete slice to independent product-edge enumeration; preserve V1 lever-overload certificate |
| Single frictionless diagonal contact / zero available contacts | Segment / point, area zero; distance criterion still meaningful |
| Moment outside exact interval, including tiny outside | Empty with exact interval witness; no tolerance-promoted feasibility |
| Rotated, translated geometry; simultaneous frame-origin shift | Correct transformed polygons when origin changes consistently; old-report/new-design replay fails |
| Budget 1/4/8 and tight target | Honest budget_exhausted unless exact proof meets goal; no silent success |
| Small lever arms, large caps, anisotropic/friction-zero inputs | Exact evidence or explicit resource/stall state; no solver-only bound claim |
| Tamper coefficients, upper bound, polygon, target, moment, design, count | Independent replay rejects even after recomputing report checksum |
| Geometry + friction + cap edit, save, reopen, refine, replay, render | Real end-to-end CLI and installed-copy runs, current files actually opened |

Independent oracle in v3/oracle.py uses only standard library, no production imports: enumerate product-triangle vertices and edges, intersect those edges with moment plane, then take an independently implemented convex hull of projected points. Limit <=5 contacts for exponential cost. Analytic fixtures add known-answer checks not derived from production formulas.

Fixed study cases: opposed_jaws at tau0 and tau0.8; orthogonal rectangle; asymmetric four-contact bench at tau3.2; rotated thin fixture; diagonal segment; all-disabled point; outside moment. Fixed budgets 8/16/32 for nonempty 2D cases. Compare original force_domain fixed-angle baseline and V3 under the SAME LP budget cap. Record actual queries, runtime, area error against independent oracle, worst oracle-to-inner distance and new certified enclosure width. Early stopping saves calls and is reported; never pretend unused calls occurred. Preserve negative/neutral cases where uniform directions are better. No tuning cases removed after results.

## Risks and visual direction

Big risks: exact input-model distinction, sign of moment dual, degenerate clipping, huge rational denominators, and false report confidence after edits. Tests above pin them. Rational fallback cost grows quadratically in contact count; budget/size limits are visible. No demand for unbounded exact computation.

Keep the V1 warm engineering-folio design; add gold dashed outer enclosure, teal inner polygon, clearly labeled absolute error and query budget, and a refinement-history panel. Save SVG for print and PNG for inspection. This is a local CLI, not a web GUI; no browser claims. Actual final renders must be opened. Original reference readings and new convex optimization/standard-library sources are recorded with exact URLs and scope in v3/docs/references.md.
