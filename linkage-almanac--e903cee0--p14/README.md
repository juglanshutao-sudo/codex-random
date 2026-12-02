# Linkage Almanac · 四杆机构位置分析

Can the proposed lift guide reach a 120° input angle? With the 100 mm frame, 45 mm crank, 72 mm coupler and 52 mm rocker in the example, closure ends at **111.8596°**. At 110° the two moving links still meet at an acute transmission angle of 15.51°. The CSV records the missing pose at 120°, and the drawing ends at the last reachable sample.

![Computed coupler trace for the example lift guide](evidence/lift-guide/trace.svg)

## Analyze an assembly

Python 3.10+ and its standard library suffice. From this directory run the following commands, choosing fresh destination names. Each successful run writes the whole bundle in one directory.

```sh
python3 linkage.py examples/lift-guide.json --out guide-open
python3 linkage.py examples/lift-guide.json --branch crossed --out guide-crossed
python3 linkage.py examples/parallel-transfer.json --out parallel
python3 -m json.tool guide-open/summary.json
```

Open `trace.svg` to see the path relative to the grounded pivots. Compare `frames.csv` between assemblies to inspect the two rocker-pin positions at a common input. Use `summary.json` to find analytic limits even when the sampled poses miss a toggle. To inspect the lift guide near its boundary, replace the example's `sweep` object with `"angles": [110, 111.85959215021533, 112]`. The resulting rows are regular, toggle and impossible. Changing the tracer point changes its path while preserving the four joint trajectories. [Example configuration](examples/lift-guide.json) · [CSV](evidence/lift-guide/frames.csv) · [Diagnostic summary](evidence/lift-guide/summary.json)

### Find usable drive angles

To keep the acute coupler–rocker transmission angle at or above a design criterion, supply a floor in degrees. For example, the guide can reach 110° geometrically, but a 40° floor permits positive travel only up to **100.2348°**. The mirrored qualifying interval begins at 259.7652° on the same turn.

```sh
python3 linkage.py examples/lift-guide.json --min-transmission 40 --out guide-40
```

The summary's `operating_windows.intervals_one_turn` lists every qualifying input interval in [0°, 360°], with flags for endpoint inclusion. Bounds come from the link lengths and specified floor, independently of the sampled angles. A zero floor selects every uniquely determined reachable pose. A 90° floor selects square coupler–rocker configurations when available. The entire scheduled trace remains available for comparison. [40° analysis](evidence/v3-guide-40.json)

### Job geometry

| Input | Meaning |
| --- | --- |
| `name`, `unit` | Drawing title and common length unit. All coordinates and errors use that unit. |
| `ground`, `crank`, `coupler`, `rocker` | Positive lengths. The fixed pivots are O = (0,0) and D = (ground,0). A is the crank tip. B joins the coupler to the rocker. |
| `point: [p,q]` | From A, move p along A→B and q along its left normal to locate the tracer P. Signed values allow offsets on either side or beyond a pin. |
| `branch` | `open` or `crossed`, using the oriented triangle convention below. The CLI can override this choice. |
| `sweep` | `start`, `stop` and an integer `intervals`. Both endpoints are included. Angles are counterclockwise degrees from +x. Descending and multi-turn sweeps are supported. |
| `angles` | An explicit array can replace `sweep`. The CSV follows the supplied order. Use unwrapped inputs such as 350, 370 to cross zero in a positive direction. |

### Closure and branch choice

Intersect the circle of radius coupler about A with the circle of radius rocker about D. With center distance d, closure requires |coupler − rocker| ≤ d ≤ coupler + rocker. On the positive half-turn (0°,180°), the open root has B to the left of A→D. The crossed root is its reflection across A→D. The labels identify algebraic assemblies, independent of whether particular drawn segments intersect. We follow each root through unwrapped crank angle. At a collinear change point with feasible poses on both sides, smoothly continuing the ideal motion swaps the signed intersection root. The physical assembly may choose either departure at such a singularity. At coincident centers with equal radii, the rocker endpoint is indeterminate and the trace breaks.

The CSV lists A, B and P coordinates, closure status, reason, segment number, acute transmission angle (0° through 90°), and the larger absolute residual of the coupler and rocker lengths. Near 0° the coupler and rocker approach collinearity. Each missing or nonunique pose leaves B and P blank. A segment also breaks across an unobserved impossible interval or coincident pose. Within a segment the SVG joins samples with straight chords. Increase the sample count to resolve curvature. The summary distinguishes sampled minima from the full-turn analytic boundary angles where the two circles touch or coincide.

Geometry errors are reported as rows. Thus an entirely unreachable schedule successfully produces its diagnostic bundle. Invalid input or an unavailable destination gives exit 2. The parent directory must exist. Use one coordinate unit, up to 100,001 samples and input angles within ±10¹² degrees. Length ratios below floating-point coordinate resolution are rejected. Normalized length comparisons coalesce boundaries within eight floating-point spacings. Interpret extremely close limiting geometries at that resolution. This is rigid planar position analysis. Clearance, joint width, friction, elasticity, loads, speed and manufacturing tolerances require other inputs and evaluation.

### Demand and comparisons

The UC Davis toolkit's published teaching workflow asks a user to enter mechanism parameters and calculate positions, coupler curves and transmission angles. MechAnalyzer's manual documents entering lengths, running forward kinematics and viewing the coupler path. These provide direct evidence that people perform this analysis. An offline sweep ledger that preserves impossible frames is our proposed workflow for reviewing a linkage design. Both supplied linkage designs are authored simulation fixtures.

| Reference consulted | Decision informed by the reference |
| --- | --- |
| UC Davis, web-based mechanism analysis, pp. 2–4 | Pair the coupler curve with angle diagnostics and allow a specific input pose. The evaluated tool covers forward position analysis. [System and workflow](https://iel.ucdavis.edu/publication/2006/ASMEJCISE.pdf) |
| MechAnalyzer v3 manual, §§2.2–2.3 | Show the coupler point and linkage in the same spatial frame. Store the input so an engineer can repeat a comparison. [User manual](https://www.rajeevlochana.com/iitd/mechanalyzer/MechAnalyzer_V3_UserManual.pdf) |
| Robert L. Williams II, Ohio University, ME 3011 supplement, §2.1 | The two rocker-angle roots supplied an independent test calculation. The coupler curve family illustrations motivated a tracer defined in moving-link coordinates. [Position kinematics and coupler families](https://people.ohio.edu/williams/html/PDF/Supplement3011.pdf) |

The manuals and paper were read as technical references. All code, fixtures and drawings here are original. Evidence covers computed coordinates, branch choice and export behavior on the tested inputs. Hardware validation has not been performed.

## Reproduce the checks

```sh
python3 checks/probe.py
python3 -m unittest discover -s tests -v
```

The parallelogram check compares B to the independently known translated crank tip. The short-link regression also measures both exported endpoint distances relative to each 1 nm link. A second calculation solves the rocker angle directly from a dot product and compares both roots and transmission angles on three length sets. The CLI tests parse the CSV, SVG and JSON; sparse schedules exercise disconnected traces. [V0 feasibility](docs/iterations/V0.md) · [V1 implementation](docs/iterations/V1.md) · [V2 numerical repair](docs/iterations/V2.md) · [V3 angle windows](docs/iterations/V3.md) · [Current test output](evidence/v3-tests.txt)

Batch 20261201-e903cee0, P14. Project owner /root/p14. The engine is in [mechanism.py](mechanism.py) and the command and drawing in [linkage.py](linkage.py).
