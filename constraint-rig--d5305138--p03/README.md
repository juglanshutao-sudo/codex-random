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
