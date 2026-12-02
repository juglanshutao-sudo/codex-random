# ServiceFold

Audit where a transit trip's ordered stop visits fit along its route geometry. On a narrow out-and-back street, the closest point on a line may lie on the outbound leg even after the bus has turned around. ServiceFold shows how enforcing travel order changes each proposed match and how far each stop lies from the resulting position.

核对公交线路上的站序与位置。每个站点都显示独立最近点、按全程站序拟合的位置，以及与运营方发布里程的差值。

## Run

Use Python 3.10+ with the standard library. From this directory:

```sh
python servicefold.py trips examples/hsl
python servicefold.py audit examples/hairpin fold
python servicefold.py audit examples/reversed swapped
python servicefold.py audit examples/hsl 1001_20261130_Ke_1_0537 --json
python servicefold.py audit data.zip TRIP_ID --threshold 75 --fail-on-distance
python -B -m unittest -v
```

At the hairpin's third stop the nearest point is **667.2 m** along the line, behind the turn at **1134.2 m**. The ordered match puts the visit at **1579.0 m** on the return leg, **13.3 m** from the stop. Compare the rows yourself in the [actual terminal output](evidence/hairpin.txt). The [Helsinki tram example](evidence/hsl.txt) fits 27 visits with a 2.99 m RMS horizontal offset.

## Reading a result

The inputs are a GTFS folder or root-level ZIP containing trips, shapes, stops, and stop_times. Select one trip ID for inspection. Numeric sequence fields determine travel order independently of CSV row order. Repeated stop IDs remain separate visits. The first vertex defines zero distance. `nearest_m` is the independent nearest projection. `along_m` measures travel along the route from that first vertex. `residual_m` measures the sideways or endpoint-to-stop displacement. JSON also records the matched pair of GTFS shape point sequence numbers and the fractional position within that segment. Equal fitted positions are allowed. For example, two reversed stops on a straight segment are both placed at their pooled least-squares position in the [reversed stop demo](evidence/reversed.txt). A cluster at one position can reveal an input order conflict.

- **nearest-backtrack** means this independent match fell behind the preceding independent match.
- **order-adjusted** means the order constraint shifted a visit by more than one metre along the route.
- **off-shape** means residual exceeds the supplied threshold, default 100 m. Operators can choose a local cutoff.

A successful audit returns status 0. Supplying `--fail-on-distance` returns 1 when any visit exceeds the threshold. Invalid inputs return 2 and a diagnostic on stderr. The command leaves the feed untouched. Flagged visits need review with the operator's alignment and stop placement data.

## Compare producer distances

The optional GTFS field `shape_dist_traveled` can use any consistent unit. ServiceFold interpolates between known pairs of shape vertex distance values and geometric chainage. The terminal's **feed gap m** is fitted chainage minus the stop's interpolated producer chainage. JSON also reports the original feed value and the straight-line distance from the stop to the point indicated by the producer. This independently tests whether the producer distance selects the same pass over an overlapping alignment. A large difference is an investigation lead. Geometry alone can admit several equally good matches.

- `declared-chainage-gap` and `declared-off-shape` flag absolute chainage and spatial discrepancies exceeding the same metre threshold. The exit-1 option tests the fitted stop's `off-shape` flag only.
- `declared-reversal` identifies decreasing producer values across successive known stop distances. `declared-out-of-range` identifies a stop outside the calibrated range.
- Missing intermediate vertex distances are interpolated between supplied anchors along the intervening polyline. At least two distinct anchors are needed. A decrease or a repeated value at different physical chainages makes the scale ambiguous. `declared-uncalibrated` marks stop declarations that cannot be mapped. No comparison is made for a stop with no declared value.

In the [HSL JSON result](evidence/hsl.json), the last declaration is 9.901 feed units. Interpolation places it at 9901.19 m, while the closest route position to that stop is 9891.28 m. Retaining the fixture's original units lets users independently reproduce the 9.91 m difference.

## Method and scope

Work in a local equirectangular metre plane using mean shape latitude and wrapped longitude relative to the first vertex. Scope is a compact local alignment with shape vertices within 150 km of that origin and mean latitude within ±85°. Coordinates and chainage are approximate. The objective is minimum total squared stop-to-shape distance in this plane, with nondecreasing geometric chainage. Independent segment projections give a lower bound. When the independent matches already respect the order, they attain the bound and the solver returns them directly.

Otherwise, the solver splits the visits into contiguous groups in shape segment order. For one group on one segment the perpendicular error is constant. Along the segment, the optimal nondecreasing positions are the bounded isotonic regression of the projected coordinates. Pool-adjacent-violators merges reversed groups at their weighted means and clips the result to the segment. Dynamic programming tries each contiguous group on each segment and recovers the lowest-cost sequence. A greedy feasible fit supplies an upper bound to exclude segments that individually cost too much. This yields a continuous optimum to floating-point tolerance, including points between the individual stop projections. Worst-case work is O(segments × visits²) and backpointers use O(segments × visits). The common ordered case requires O(segments × visits) work. This command scans the input tables for one trip on each invocation.

## Demand and design references

GTFS publishers receive a specific “Stops Match Shape In Wrong Order” warning as well as stop/origin-distance discrepancy notices. That is direct evidence of a feed-debugging task. The proposal that a per-trip, offline, numerical comparison helps diagnose it is a design inference. We have not conducted producer usability interviews. [Google Transit static validation guidance](https://developers.google.com/transit/gtfs/guides/static-errors-warnings)

| Reference studied | Concrete comparison |
| --- | --- |
| [GTFS Schedule Reference, shapes.txt](https://gtfs.org/documentation/schedule/reference/#shapestxt) | Sequence numbers may skip values. Stops can be near a segment between vertices. Retracing and self-crossing make distance-along-shape useful. The audit retains both sequence IDs and computes segment interiors. |
| [PostGIS ST_LineLocatePoint](https://postgis.net/docs/ST_LineLocatePoint.html) | Returns a closest point's fractional position along a line. Independent projection in ServiceFold supplies a comparable baseline in metres. The sequence constraint across visits supplies the second result. |
| [Google Transit static validation](https://developers.google.com/transit/gtfs/guides/static-errors-warnings) | Its list distinguishes ordering and location errors. ServiceFold provides separate order and residual flags and exposes the selected segment so a producer can investigate either. |
| [GTFS best practices](https://gtfs.org/documentation/schedule/schedule-best-practices/#shapestxt) | Recommends shapes approach served stops within 100 m. This informs the default operational threshold. |

## Data, tools and verification

The hairpin is a purpose-built counterexample. The [HSL fixture and attribution](examples/hsl/ATTRIBUTION.md) document the licensed production source, feed version, archive digest, filtering and units. Output and fixtures support local checks without a network. Tools used include Python, the standard CSV, ZIP and unittest libraries, and direct source/standards inspection. The [iteration record](evidence/iterations.md) links the probe, four stages, independent finding, correction, tests and full-feed reproduction. [V1 independent review](evidence/review-v1.md) Project owner is /root/p06 in batch 20261201-fe49a5ab. This is a CLI for per-trip geometry inspection; full schedule validation and live vehicle matching are beyond scope.
