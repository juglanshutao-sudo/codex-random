# Facet Ledger

Proof-cut a convex gemstone from a rectangular rough, one lap plane at a time. Each cut records the vertices that survive, their supporting faces, removed volume, and the IDs of lost facets. The printable drawing links visible faces to the cutting order.

![Three views of the Meridian proof with numbered facets and a tier key](evidence/sheet-preview.png)

## Try the two table settings

Use Python 3.10+ from this directory. All commands use the standard library.

```sh
python facet.py --help
python facet.py proof examples/undercut.json my-proof
python facet.py verify my-proof
python facet.py compare examples/undercut.json examples/overcut.json
python -m unittest discover -s tests -v
```

Open `my-proof/print.html` for the drawing and cutting schedule, or print [the three-page A4 diagram and cutting sequence](evidence/meridian-sheet.pdf). The output directory must be new. To reopen the included proof immediately, run `python facet.py verify evidence/meridian`.

Both designs use the same 8 mm cube, 32-tooth gear and first 24 cuts. The high table at 1.68 mm retains all eight crown mains. The low table at 0.24 mm erases faces F017–F024 on cut 25. Remaining volumes are 87.417388 and 57.580374 mm³. Look up step 25 in each ledger to distinguish the first changed plane, a lost face, and changed meets. [Raw comparison](evidence/overcut-comparison.json)

## Write a design

```json
{
  "title": "First table",
  "blank_mm": [6, 6, 4],
  "gear": 32,
  "tiers": [
    {"name": "Table", "side": "crown", "angle_deg": 0, "indices": [0], "depth_mm": 0.75}
  ]
}
```

- The blank is centered at (0, 0, 0). Spans are physical X, Y and Z lengths in mm. This example leaves its top at Z = 1.25 mm.
- A tier expands the indices **in the stated order**. The gear accepts 0 through gear−1. Index 0 points to +Y, and indices increase clockwise looking at the selected side with +Y up. A quarter turn points to +X on crown and −X on pavilion.
- Angle is the inclination of the lap plane from horizontal. A crown table is 0°, a vertical girdle is 90°. For azimuth φ = 2π·index/gear, tilt θ and s = +1 for crown or −1 for pavilion, the outward unit normal is (s sin φ sin θ, cos φ sin θ, s cos θ). Keep n·p ≤ d.
- Supply exactly one setting per tier. `offset_mm` gives d, the **signed perpendicular distance** from the center. `depth_mm` is the inward distance from the original blank's supporting plane in that direction, so d = Σ |nᵢ|·spanᵢ/2 − depth. A repeated depth is always referenced to the original blank. The third option, `through_faces`, locks the plane to an existing vertex as shown below.
- Gear 2–720, 0–128 tiers, ≤360 individual cuts, spans 0.001–100,000 mm, minimum span ratio 10⁻⁶. An empty tier list emits a rough-only drawing. The limits cover classroom-sized designs and bound the detailed trace.

## Cut through a known meetpoint

In [the locked wedge](examples/locked-wedge.json), the first cut leaves a horizontal table at Z = 0.5. Its intersection with the original +X and −Y faces has coordinates (1, −1, 0.5) mm. The next tier gives `"through_faces": ["rough+X", "rough-Y", "F001"]` with crown angle 45° and index 0. The engine locates that vertex on the **current** mesh and sets the offset to n·p. Its signed value is −0.3535533906 mm. The resulting cap still passes through the chosen point even though the cut erases F001.

```sh
python facet.py proof examples/locked-wedge.json my-wedge
python facet.py verify my-wedge
PYTHONPATH=. python tests/meet_oracle.py
```

Choose three distinct supporting face IDs from a prior step's `meets.csv` row. The selected faces must still meet at exactly one live vertex immediately before **each** indexed cut, including later indices in the same tier. An inactive face, a misspelled ID or three faces without a common vertex rejects the design before publishing. The ledger records the requested IDs, resolved coordinates and signed offset. This constraint supports intersection vertices. It does not interpolate positions along edges. [15 analytic prism comparisons](evidence/locked-wedge-oracle.json)

## What the proof contains

| File | How to use it |
|---|---|
| [design.json](evidence/meridian/design.json) | Full replay input, including the initial rough and tier settings. |
| [ledger.json](evidence/meridian/ledger.json) | Each step's outward plane and input setting, event, erased facets, area, volume, incidence counts, residual, meetpoints with their supporting face IDs, and final polygons in mm. |
| [meets.csv](evidence/meridian/meets.csv) | Scan or filter step / XYZ / supporting face IDs in a spreadsheet. |
| [sheet.svg](evidence/meridian/sheet.svg) | A4 vector sheet with compact tier settings. Read a face number as its cutting step. Retained rough faces use axis signs. Hovering a visible SVG polygon reveals its ID and index. |
| [print.html](evidence/meridian/print.html) | Self-contained drawing plus every index, angle, offset, event, remaining volume and erased ID. Print landscape. |

`cuts` introduces a positive-area cap. `misses` leaves clearance. `grazes` touches an edge or vertex. `duplicate` matches an exposed supporting plane. `empties` leaves zero 3-D volume, including collapsed faces, lines or points. Later rows read `already_empty`. An invalid input or an unresolved mesh exits with code 2 and publishes no partial directory. A valid design that consumes the rough produces a successful empty proof.

`verify` reopens the bundled design, recomputes geometry and invariants, and byte-compares all five artifacts. It detects drift against the bundled design. Replacing the whole design and replaying it creates a new internally consistent proof. The verifier also recognizes and reproduces the original V1 print layout for saved V1 bundles. Byte checks require compatible Python float and math-library behavior.

## Geometry and scope

The clipping engine trims each existing polygon, caches intersections by undirected edge, then orders the cap around its normal. Each step checks opposing edge pairs, Euler characteristic 2, non-growing positive volume, on-plane faces and feasibility under all applied half-spaces. Classification distance is 10⁻⁹ of the largest initial span. The audit permits four such units for accumulated vertex residuals. Positive volume below the classification band may collapse. Vertices within that band of a plane retain their coordinates. Facet IDs describe *active* supporting polygons.

The indexed schedule uses three orthographic views with independently fitted scales. Nearly edge-on faces can be too narrow for printed numbers. The SVG titles and numeric ledger retain the IDs. This proof models convex rough, ideal planes and rigid indexing. The examples are original virtual exercises. Optical performance, lap calibration, chipping and polishing require other models or physical testing.

See [development and visual checks](ITERATIONS.md), the [charter and comparison to three faceting references](DESIGN.md), and the [MIT license](LICENSE). Source, examples, layout and generated evidence were authored for this project. The host system supplies fonts at render time. The included PDF embeds subsets from the system DejaVu, Liberation and Noto families. Their license notices are [included here](evidence/PDF-font-licenses.txt).
