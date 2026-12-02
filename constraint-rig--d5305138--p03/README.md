# Constraint Rig · 闭链约束台

Compare RATTLE against projected RK4 for a planar four-bar mechanism with two fixed pivots and two moving point masses. Change the geometry, select either assembly, drive the outer joint and replay the resulting numerical motion.

![Motion from driven example](evidence/motion.gif)

## Run

Use Python 3.10+ from this directory.

```sh
python -m pip install -r requirements.txt
python -m constraint_rig simulate examples/rig.json --method rattle --out run
python -m constraint_rig replay run --out motion.gif
python -m constraint_rig simulate examples/rig.json --method rk4 --out comparison
python -m constraint_rig study --out study-out
python -m unittest discover -s tests -v
```

### Input

JSON fields are optional, with defaults in the table. A and D are fixed, and the moving joints are B and C. The fourth link DA is fixed.

| Fields | Units and default |
|---|---|
| anchor, pivot | World coordinates of A and D in m, [0,0] and [1.4,0] |
| lengths | AB, BC, DC in m, [0.6,1.15,1] |
| masses | B, C in kg, [1,1.6] |
| angle, speed | AB counterclockwise from world +x, 0.8 rad and 0.4 rad/s |
| sign | +1 or −1, default +1. Sign of oriented area (D−B) × (C−B) |
| gravity | Downward acceleration, 9.81 m/s² |
| drive, frequency | Horizontal force amplitude at C, 0 N, with angular frequency 3 rad/s |
| duration, steps | 0.4 s in 40 equal steps |
| tolerance, max_iterations | Maximum rod-length deviation 1e−12 m, up to 15 Newton updates per step |

Signs label circle-intersection assemblies. At the default initial angle +1 gives a simple polygon; −1 gives a crossed polygon. Other geometries can differ. Exact tangencies and branch changes terminate a fixed-branch run. Velocities derive from the input angular speed and exact chart tangent. This ideal model omits link inertia, friction, and collisions.

### Output

Each simulation writes its effective rig, a summary and one trajectory row per accepted state, including t=0. Coordinates and velocities use metres and seconds. The largest absolute rod-length error and largest absolute radial relative speed are separate from endpoint error against the reduced reference. Energy is kinetic plus gravitational. Work integrates horizontal drive power by trapezoidal quadrature. Balance equals energy change minus drive work. Each row includes oriented area normalized by the BC length and BD separation, branch, mass-weighted Gram condition number, and Newton iteration count. A failed attempt contributes work counters and failure time; its trial coordinates are excluded. Initial failures have no trajectory rows. Exit codes are 0 for success, 1 for model/solver failure, and 2 for invalid invocation, configuration or I/O.

In the study, fixed.csv holds 36 runs, matched.csv 12 forward/reverse comparisons, and stress.csv all six toggle attempts. frontier.csv retains nondominated configurations within each forcing/assembly case. Cost sums four counted operations with unit weights; force-only matched budgets and the individual counts remain available. Trajectory diagnostics are outside solver costs. Reference evaluation count is bounded separately. See [frozen protocol](docs/protocol.md), [model derivation](docs/design.md), [references](docs/references.md), and [measured results](docs/owner-report.md).

![Measured cost and Cartesian endpoint error](evidence/study/cost.png)

## V3 · Signed three-substep RATTLE

The `triple` method combines three RATTLE solves with positive, negative, positive time increments. It checks the assembly and Cartesian rank at each internal endpoint. A signed step can evaluate the sinusoid outside its enclosing output interval. On failure, the summary gives the attempted stage endpoint, its stage number, the enclosing macrostep endpoint and the number of completed stages. The trajectory contains only fully accepted macrosteps.

```sh
python -m constraint_rig simulate examples/rig.json --method triple --out composed-run
python -m constraint_rig replay composed-run --out composed-motion.gif
OPENBLAS_NUM_THREADS=1 python -m constraint_rig composition-study --out composition-out
```

![Three solvers on the frozen accuracy grid](evidence/composition/convergence.png)

At matched force budgets, three-stage RATTLE reduced endpoint error relative to ordinary RATTLE on all 12 tight-tolerance comparisons. Projected RK4 had the smallest endpoint error in each. The finest observed composition slopes were 4.002–4.004 at a 1e−12 m constraint tolerance, whereas the negative assembly achieved only 0.225 at 1e−8 m. All three methods failed every fixed-step near-toggle stress case. [Protocol and assumptions](docs/protocol-v3.md) · [Raw experiment tables](evidence/composition/) · [Driven replay](evidence/composed-motion.gif).

The V3 study's reverse pass advances from T to 0 with negative time increments and terminal velocities unchanged. This tests the inverse numerical map, including the driven force's original clock. The V1 autonomous velocity-flip experiment remains available. Per-cell wall measurements in timings.csv cover the forward simulation including initialization and diagnostics, with reference, plotting and file export excluded. Elapsed times vary on rerun.
