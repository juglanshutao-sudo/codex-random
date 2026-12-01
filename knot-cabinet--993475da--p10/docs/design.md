# Projection and print

The viewer selects a closed curve, explores its projection, edits the gap and paper, then freezes a reproducible print. The design centers the gap as the evidence of a strand passing underneath. Technical ambition is correct layer order and clean plate geometry under camera motion. Publication ambition is a vector artifact that stands alone on paper.

## Four directions considered

| Direction | Composition and material | First action and tradeoff |
|---|---|---|
| Rigger's board | Dark timber, hand-painted compact labels, actual pegs around a rectangular cord layout | Move a peg. Good for constructing physical lashings, implies changing the knot itself when this project changes the projection. |
| Shadow theater | Floating black silhouette against a bright scrim, nearly empty stage, large lit camera dial | Swing a light. Shadow communicates projection, but flattening color makes individual strands and crossings hard to follow. |
| Dissection folio | Split pages with numbered crossing enlargements and mirrored description columns, thin vermilion pen over cream stock | Trace one encounter at a time. Strong for analysis, takes area away from the printable composition. |
| Intaglio proof table — chosen | One large indigo sheet inside a putty mat, fine brass-colored contours, wide italic title and a compact side drawer | Turn the sheet's subject, then freeze a proof. The same engraving and intentional paper gaps become the exported plate. |

The default paper/strand pairing is ultramarine and warm metal. Oxblood/cream and ivory/graphite change both ink and stock. A uniform working surround keeps all three proofs legible. System serif, sans and monospace stacks maintain offline operation. The actual SVG includes its own colors, graphic geometry and fallback typefaces. Keyboard focus has an independent warm outline. The work stays still until directly manipulated.

## Three inspected references

* The Knot Atlas trefoil record identifies the trefoil with the (3,2) torus knot and exhibits many diagrammatic interpretations of one object. It informed the specimen naming and our separation of knot identity from the live crossing count. [Knot Atlas — 3₁](https://katlas.org/wiki/3_1)
* KnotPlot presents interactive 3D knots as well as decorative galleries and PostScript examples. Its separation between manipulating a spatial object and composing a finished visual motivated the studio/frozen-proof transition. [The KnotPlot Site](https://knotplot.com/)
* MathWorld's torus knot entry relates the winding integers to the minimum crossing number and lists the trefoil, cinquefoil and 8₁₉. These catalog values provide independent reference counts for the axial views. A rotated projection can exceed the minimum. [MathWorld — Torus Knot](https://mathworld.wolfram.com/TorusKnot.html)

All sampled curves, engravings, icons and UI graphics are generated or drawn here. No external fonts, art assets, runtime packages or remote services are required.

## Computational choices

For each torus knot, sample x = (1.85 + 1.05 cos(qt)) cos(pt), y = (1.85 + 1.05 cos(qt)) sin(pt), z = 1.10 sin(qt). For the figure eight use x = (2 + cos(2t)) cos(3t), y = (2 + cos(2t)) sin(3t), z = sin(4t). Azimuth rotates the object about its vertical axis, tilt tips it around the horizontal axis, and a fixed roll orients each specimen on the page. Reflection flips the final image horizontally.

Join 480 samples cyclically. Test non-neighbor segment pairs including wrap adjacency, prune their bounding boxes, and solve two planar segment parameters. Half-open segments count a shared endpoint once. Interpolate depth at both parameters, record the lower branch's accumulated arc length, and cut an interval adjusted for cable width, requested gap and crossing angle. Sort both visits of every crossing by cyclic arc length and reserve a window around each, including the upper visit. Scale the pen and requested gap together until adjacent windows occupy at most 90% of their intervening arc. Union the lower cut intervals around the circular seam, then engrave each remaining run with offset filaments. The result uses SVG paths and actual missing lengths of cable.

A projection with unresolved depth, collinear overlap, detected crowding, collapsed segments or a near-tangent crossing shows a warning and requires a camera adjustment before freezing. The print also requires at least 0.9 mm of fitted pen width; this is a compositional threshold for this edition, not a printer specification. These are finite-sampling diagnostics. The studio does not certify topological regularity for arbitrary continuous curves. The supported input is the four named embeddings.

## Validation contract

V0 required correct 3, 4, 5 and 8 crossings at two resolutions, interpolated depths on a hand-computed example, opposite signed crossings after reflection, reversed depth ordering under z inversion, and safe interval wrapping. V1 additionally required desktop and touch workflows, a real SVG download reopening independently, deterministic file bytes, and self-contained presentation. See the [verification record](verification.md).
