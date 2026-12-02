# Crease Census · 折痕顶点诊断

Find the first crease assignment to revisit when a planar origami pattern fails an interior-vertex test. Import an unfinished FOLD pattern or type one fan’s sector angles. The command prints angular witnesses, propagates mountain/valley choices across shared edges, and exports individual candidates for further study.

## Try a diagnosis

Requires Python 3.10+ and its standard library. Verified with Python 3.12.14 on Linux. Run these from this directory.

```sh
python census.py examples/pair-conflict.fold
python census.py examples/pair.fold --cap 2
python census.py examples/pair.fold --cap 2 --index 1 --export candidate.fold
python census.py candidate.fold
python census.py examples/minimum.json --json
python census.py examples/plateau.json --json
python census.py --help
python verify.py
```

In the first pattern, two equal-sector crosses share edge 0. Vertex 0 already has three mountains, so it forces edge 0 to V. That leaves vertex 1 with four valleys. The report identifies both vertices and the edge to investigate. In the unfinished version, 32 different strings survive the local tests. The second command returns the first two. The third writes the second candidate to a new file. Existing files are protected. The fourth checks that assignment again. The tool runs offline, works with redirected stdin (`-`), and writes either text or JSON to stdout. A completed diagnosis, including a contradiction, exits 0. An input, option, or export error exits 2 with a message on stderr.

## Prepare input

**One measured interior fan.** In counterclockwise order, enter one ray label and one sector angle for each crease. Entry `sectors_deg[i]` spans ray `i` to ray `(i+1) % n`. Input angles must sum to 360° within 1e-8°. M and V are assigned active creases. U is an active crease whose sign is unknown. Missing assignments default to U.

```json
{"sectors_deg":[60,90,120,90],"assignments":["M","M","U","U"]}
```

**A planar crease pattern.** Supply one standalone FOLD frame with 2D `vertices_coords`, zero-based `edges_vertices` and an explicit `edges_assignment` of B/M/V/U. Closed B loops bound the sheet. Nested loops define holes by odd/even containment. Add vertices at intersections and split both edges before import. All represented vertices must be used. Overlaps, duplicate coordinates, self-loops, open borders and nonboundary edges outside the sheet are input errors. Faces are unnecessary. Folded forms, inherited or multi-frame inputs, cuts, joins, flat/inactive edges and 3D coordinates are outside this importer. Export retains metadata and topology, sets the candidate labels, and removes optional current/legacy fold-angle arrays because it computes signs only. Derived metadata supplied by other tools may need regeneration.

## Read the evidence

- `edges_ccw` gives the original edge IDs in angular order. `sectors_deg` starts at each corresponding edge. All lengths and angles in an angular report are independent of page zoom or orientation.
- Kawasaki’s alternating-angle test requires even active degree and equal alternating sums. A report gives both sums and their signed difference. The default allowable absolute difference is 1e-6°. Use `--tol` between 0 and 1° to model measurement precision. The same tolerance sets the minimum gap to both neighbors before a strict local minimum requires opposite border signs.
- Hull’s equal-minimum rule applies to a circular run of *k* consecutive equal sectors with strictly larger immediate neighbors on both ends. On the *k+1* creases that bound and subdivide the run, the absolute difference between mountain and valley counts is 0 for odd *k* and 1 for even *k*. A single strict minimum is its two-crease case. The report lists each longer run’s sectors, flanking sectors, original crease IDs, angle and allowed mountain totals. For the six-ray plateau example, edges 0, 1 and 2 border two 30° sectors. At least one and at most two of those edges must be mountains. The three preassigned mountains explain the contradiction at the root.
- Equality is exact for decimal sector inputs. For FOLD data, each directed angle is represented by the rational dot product and determinant of consecutive rays, scaled by their largest absolute component. Two angles are equal exactly when these normalized pairs coincide. This handles different ray lengths, wrapping runs and arbitrary orientation. Equal values across the entire fan have no larger flanks and produce no plateau. Distinct values within the measuring tolerance do not establish equality. A flank must exceed the plateau by more than `--tol`; lowering tolerance changes which measured minima activate. Printed degree values are rounded for display.
- Maekawa’s test permits mountain totals of degree/2 minus or plus one. Whole-vertex counts, plateau counts and opposite pairs propagate until nothing changes. The search branches on an unresolved crease incident to the most tested vertices, breaking ties by input ID. It visits M before V. One edge has one sign, even where it meets two interior vertices.
- Each candidate is indexed by **original edge ID**. An edge between two boundary vertices receives no interior test. If it was U it remains U and appears in `unconstrained_unknown_edges`. Enumeration counts assignments on active interior constraints, without multiplying boundary-only possibilities. An input with no interior vertices has its own status.
- `complete=true` means all assignments for the selected tests were accounted for (or geometry ruled them all out). `complete=false` means pending branches remain. `--cap` limits returned candidates (default 16) and `--nodes` limits processed search nodes (default 50,000). Reaching the node budget without a witness gives `undetermined`. A first rejected branch explains that branch only. A complete zero-candidate search or a geometry failure establishes a contradiction under the stated assumptions.
- Passing is a **necessary-condition screen**. It leaves face overlap, layer order, rigid motion, finite thickness and global flat-foldability unresolved. Near numerical thresholds the toleranced result depends on measurement precision. A solution and its global M/V complement count separately if both respect given signs.

The CLI reads decimal JSON numbers in base ten, retains their exact values for export and converts geometric coordinates to rationals before subtracting the local vertex origin. The preflight uses bounding boxes and exact orientation tests. Angular ray ordering and equality are exact. FOLD angular magnitudes use floating-point atan2 on normalized local dot products and determinants; extreme angular gaps may remain numerically indistinguishable. Direct sector input uses rational differences for the alternating-angle test. Input geometric decimal tokens allow up to 256 coefficient digits and 256 fractional decimal places. Python API callers who supply binary floats are responsible for precision already lost before the call. Limits are 2 MB of input, 512 vertices and edges in FOLD mode, and 128 rays in sector mode. Geometry checks are quadratic in the edge count. Search is exponential in the worst case. Candidate limits and node budgets bound different costs.

## Need and comparators

Observed 2026-12-01, Origami Simulator’s public interface offered “Import... (SVG / FOLD)” and a strain visualization in Advanced Options. The FOLD project published a shared representation for the same geometry and assignment data. These observations establish an import-and-inspect workflow. We infer that a designer preparing a physical test can benefit from an earlier, edge-indexed explanation when two vertices demand conflicting signs. No interviews or measured time savings are claimed.

| Inspected source | What it supports | Difference and remaining gap |
|---|---|---|
| [FOLD project](https://edemaine.github.io/fold/) and [v1.2 specification](https://github.com/edemaine/fold/blob/master/doc/spec.md), accessed 2026-12-01 | Interchange for topology, frame data and crease assignments, including B/M/V/U/F/C/J. | Census reads a bounded planar subset, performs local tests and exports a candidate. General FOLD frame operations are outside its scope. |
| [Origami Simulator](https://origamisimulator.org/), accessed 2026-12-01 | Imports patterns and shows deformation and internal strain during folding. | Census supplies discrete sign choices and contradictions. It has no deformation solver or strain display. |
| [H. Kawasaki, JORSJ 60(3), 393–399](https://www.jstage.jst.go.jp/article/jorsj/60/3/60_393/_pdf), July 2017, inspected 2026-12-01 | Page 393, Theorems 1.1–1.2 give alternating angles, opposite signs around a strict local minimum, and a sign-count difference of two. | Census implements these selected tests across shared edges. Its enumeration does not construct a layer ordering or solve the paper’s twist-fold systems. |

Hull’s plateau condition is detailed in Thomas C. Hull, *Counting Mountain-Valley Assignments for Flat Folds*, Theorem 4. The [primary paper](https://www.researchgate.net/profile/Thomas-Hull-2/publication/220620720_Counting_Mountain-Valley_Assignments_for_Flat_Folds/links/53f47f3f0cf2fceacc6e84ad/Counting-Mountain-Valley-Assignments-for-Flat-Folds.pdf) and the [independent V1 review](reviews/v1-practice.md) identify the exact hypothesis used in V3. No paper content is bundled.

The sample geometry, implementation and tests were authored for this project. The references informed interoperability, workflow and mathematics. No third-party code, artwork, crease files or paper excerpts are distributed. The article lists copyright © The Operations Research Society of Japan. Reference sites and software retain their respective licenses.

## Versions and repeatability

| Stage | Goal, change and result | Remaining question |
|---|---|---|
| V0 | Recorded the feasibility criteria before implementation in [v0-plan.md](evidence/v0-plan.md). Ran `python evidence/v0.py`. Independent truth tables found eight equal-cross candidates and disjoint shared-edge domains V/M. See [raw output](evidence/v0.txt). | Would imported topology and shared-sign propagation agree with exhaustive search? |
| V1 | Implemented import, preflight, toleranced geometry, shared constraint search, witnesses and export. `python verify.py` checks all 128 assignments of the adjacent pair against 100 seeded partial inputs and all 64 assignments of each of 50 six-ray fans, plus truncation, edge cases and an export round trip. See [test output](evidence/v1.txt). | Subsequent [independent review](reviews/v1-practice.md) identified decimal precision loss and an omitted plateau rule. |
| V2 | Reproduced the precision failure ([before](evidence/v2-before.txt)). Decimal-preserving import/export, exact local differences and normalized angles restore all 32 assignments after 10⁻⁶ scaling and a 999999999999-unit translation. Candidate 17 survives export and re-import; a real duplicate still fails. Run `python verify_precision.py` ([after](evidence/v2.txt)). | FOLD angle magnitudes still use floating-point trigonometry. |
| V3 | Reproduced the formerly admitted MMMMVV ([before](evidence/v3-before.json)). Hull plateau propagation now rejects it in one search node and identifies the three offending edges ([after](evidence/v3-witness.json)). The [release verifier output](evidence/v3-release.txt) covers independently enumerated even- and odd-length runs, rotations, ties, near-equalities and exact FOLD angles. | Independent release review pending. Layer order and global folding feasibility remain open. |

Historical V1 snapshots retain their original report schema. Generate current detailed reports with `python census.py examples/pair-conflict.fold --json` ([V1 snapshot](evidence/conflict.json)) and `python census.py examples/pair.fold --cap 2` ([V1 snapshot](evidence/pair.txt)). Additional fixtures isolate an [angle error](examples/angle-error.json), [strict minimum](examples/minimum.json) and [equal cross](examples/cross.json).
