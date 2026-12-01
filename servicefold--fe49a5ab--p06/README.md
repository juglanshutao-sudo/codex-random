# ServiceFold

Audit where a transit trip's ordered stop visits fit along its route geometry. On a narrow out-and-back street, the closest point on a line may lie on the outbound leg even after the bus has turned around. ServiceFold shows how enforcing travel order changes each proposed match and how far each stop lies from the resulting position.

## Run

Use Python 3.10+ with the standard library. From this directory:

```sh
python servicefold.py trips examples/hsl
python servicefold.py audit examples/hairpin fold
python servicefold.py audit examples/hsl 1001_20261130_Ke_1_0537 --json
python servicefold.py audit data.zip TRIP_ID --threshold 75 --fail-on-distance
python -B -m unittest -v
```

At the hairpin's third stop the nearest point is **667.2 m** along the line, behind the turn at **1134.2 m**. The ordered match puts the visit at **1579.0 m** on the return leg, **13.3 m** from the stop. Compare the rows yourself in the [actual terminal output](evidence/hairpin.txt). The [Helsinki tram example](evidence/hsl.txt) fits 27 visits with a 2.99 m RMS horizontal offset.

## Reading a result

The inputs are a GTFS folder or root-level ZIP containing trips, shapes, stops, and stop_times. Select one trip ID for inspection. Numeric sequence fields determine travel order independently of CSV row order. Repeated stop IDs remain separate visits. The first vertex defines zero distance. `nearest_m` is the independent nearest projection. `along_m` measures travel along the route from that first vertex. `residual_m` measures the sideways or endpoint-to-stop displacement. JSON also records the matched pair of GTFS shape point sequence numbers and the fractional position within that segment.

- **nearest-backtrack** means this independent match fell behind the preceding independent match.
- **order-adjusted** means the order constraint shifted a visit by more than one metre along the route.
- **off-shape** means residual exceeds the supplied threshold, default 100 m. Operators can choose a local cutoff.

A successful audit returns status 0. Supplying `--fail-on-distance` returns 1 when any visit exceeds the threshold. Invalid inputs return 2 and a diagnostic on stderr. The command leaves the feed untouched. Flagged visits need review with the operator's alignment and stop placement data.

## Method and scope

Work in a local equirectangular metre plane using mean shape latitude and wrapped longitude relative to the first vertex. Scope is a compact local alignment with shape vertices within 150 km of that origin and mean latitude within ±85°. Coordinates and chainage are approximate. For each stop and segment, V1 builds the clamped perpendicular foot and both endpoints. A prefix-minimum dynamic program selects a nondecreasing path through these candidates minimizing total squared horizontal error. A straight out-of-order cluster on a single segment can have a better continuous solution between candidates. Trip geometry alone also cannot reveal the true pass on perfectly overlapping track without other evidence.

## Demand and design references

GTFS publishers receive a specific “Stops Match Shape In Wrong Order” warning as well as stop/origin-distance discrepancy notices. That is direct evidence of a feed-debugging task. The proposal that a per-trip, offline, numerical comparison helps diagnose it is a design inference. We have not conducted producer usability interviews. [Google Transit static validation guidance](https://developers.google.com/transit/gtfs/guides/static-errors-warnings)

| Reference studied | Concrete comparison |
| --- | --- |
| [GTFS Schedule Reference, shapes.txt](https://gtfs.org/documentation/schedule/reference/#shapestxt) | Sequence numbers may skip values. Stops can be near a segment between vertices. Retracing and self-crossing make distance-along-shape useful. The audit retains both sequence IDs and computes segment interiors. |
| [PostGIS ST_LineLocatePoint](https://postgis.net/docs/ST_LineLocatePoint.html) | Returns a closest point's fractional position along a line. Independent projection in ServiceFold supplies a comparable baseline in metres. The sequence constraint across visits supplies the second result. |
| [Google Transit static validation](https://developers.google.com/transit/gtfs/guides/static-errors-warnings) | Its list distinguishes ordering and location errors. ServiceFold provides separate order and residual flags and exposes the selected segment so a producer can investigate either. |
| [GTFS best practices](https://gtfs.org/documentation/schedule/schedule-best-practices/#shapestxt) | Recommends shapes approach served stops within 100 m. This informs the default operational threshold. |

## Data, tools and verification

The hairpin is a purpose-built counterexample. The [HSL fixture and attribution](examples/hsl/ATTRIBUTION.md) document the licensed production source, feed version, archive digest, filtering and units. Output and fixtures support local checks without a network. Tools used include Python, the standard CSV, ZIP and unittest libraries, and direct source/standards inspection. The [iteration record](evidence/iterations.md) links the probe and test outputs. Project owner is /root/p06 in batch 20261201-fe49a5ab. This is a CLI for per-trip geometry inspection; full schedule validation and live vehicle matching are beyond scope.
