# Independent C plan before reruns

Reviewer `/root/research_c`; no implementation or A/B participation. Bindings in source-manifest.json.

Execute the complete frozen V1 study (36 fixed, 12 matched, 6 stress) and complete V3 matrix (72 regular forward/back pairs plus 9 stress attempts), tests and a fresh driven triple replay. Reproduce numeric artifacts, excluding declared wall timings. Independently rerun all 72 V3 pairs while instrumenting actual force, Jacobian, rod and linear-solve calls, including initialization and failed attempts. Save raw trajectories compressed and recompute rod/radial constraints, energy, work, reversibility, endpoint errors and order directly from raw state arrays.

Independent physical oracle: solve the rocker angle from the scalar trigonometric closure (rather than importing the author's circle-intersection chart), differentiate the implicit scalar relation, derive the effective inertia and potential derivative, and integrate the resulting Lagrange equation with Radau. Refine oracle tolerances and report the discrepancy. The two conservative branches and driven positive branch are all covered.

Selected falsification boundaries: loose tolerance must retain loss of composition order; all near-toggle attempts retain failures and costs; actual signed force clocks must leave the enclosing time interval; force-free parallelogram will be checked against both exact physical rotation and the independently derived RATTLE discrete angle increments asin(h*omega), including signed three-stage composition. A forced Newton failure must count attempted work without adding a failed state.

Initial opened image: evidence/composition/convergence.png. Three small panels show both branches and the driven case with clear units and differentiated markers/styles. The RK4 curve is below composition at every plotted budget, while composition improves over ordinary RATTLE. Thus the picture already displays a limitation; it does not imply universal method dominance or behavior at the loose tolerance. Actual replay frames will be opened separately.
