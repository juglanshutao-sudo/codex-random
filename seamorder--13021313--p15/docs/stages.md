# Stage record

## V0 · Check the uncertain junction

`python evidence/v0.py` reproduces the axis-aligned experiment in [v0.txt](../evidence/v0.txt). The T block allows only x=2 at the root. On its right side y=2 becomes legal. All four candidate interior grid lines cut a patch in the five-patch spiral. This initial experiment used rectangles and assumed a valid tiling.

## V1 · End-to-end decision and replay

The validated convex-integer input now covers slanted and segmented seams. The project includes the planner, bottom-up plan replay, independent obstruction verification, and numbered SVGs. The README commands regenerate both full examples. Signal Flags verifies four joins. Framed Pinwheel identifies five trapped pieces, excluding its attachable border. Five test groups cover single pieces, winding and collinearity, external geometry and partition errors, altered certificates, duplicate JSON keys and the CLI. Printable sheets currently auto-fit the drawing in finished-face orientation. A paper-side view at declared physical size remains a concrete reference gap.
